# OFL-SVC-002 — detached adversarial review

## Review identity

- Mode: detached read-only worktree
- Base: `707e55d9425098cd4c8c81d8fcc234d846f92521`
- Reviewed implementation: `eb3e2cb83498b2bac4096f7165a4984443e05f00`
- Evidence tree: `ab68529`, clean before and after all probes
- Reviewer role: authentication, queue/concurrency, process containment,
  publication, recovery and container-boundary adversary

## Verdict

**CHANGES_REQUIRED** — eight Major and two Minor findings are open.  The
implementation correctly delegates one accepted Kernel, fails closed on the
real runtime identity, publishes one real exact bundle, and completes a real
backup/restore drill.  The detached attacks nevertheless found secret-path,
disk-admission, crash-window, audit, backup-path, readiness and restore-authority
gaps that the existing 29 tests do not detect.

## Attack coverage

- Reconstructed HTTP/auth/session/CSRF/CORS and queue state requirements from
  the specification, then traced each endpoint into SQLite transitions.
- Attacked final and parent symlinks, path resolution, permissions and secret
  file opening.
- Compared disk usage at a container parent layer and a deliberately distinct
  artifact tmpfs mount.
- Killed a process supervisor after `start_new_session` and before persistence;
  observed the child reparented to PID 1.
- Mutated append-only audit rows directly through a normal application DB
  connection.
- Injected incompatible worker identities into fresh heartbeats.
- Created a backup under a symlinked parent and immediately passed the returned
  path to the project's own verifier.
- Backed up/restored an active session and checked authentication after restore.
- Inspected Compose ports, networks, mounts, runtime identity and secret names;
  searched for dotenv, raw supplied credential, Docker socket and privileged
  execution.
- Re-ran the full detached service suite: 29 passed in 6.22 s; the worktree
  remained clean.

## Findings

### OFL-SVC-002-F001 — Major — configuration resolves away secret symlinks before validation

Evidence: `service/config.py:82-90` stores `Path.resolve()` for both protected
files; `service/security.py:23-29` therefore receives the target and its
`is_symlink()` check can no longer see the configured link.  A detached probe
provisioned valid files, configured two symlinks, and printed:

```text
configured_paths_are_symlinks False False
accepted True
```

The reader also checks then reopens by pathname, so a local swap exists between
`stat` and `read`.  Provisioning follows symlinked parent directories.

Impact: a redirected verifier/pepper path can be accepted contrary to the
protected-file contract.  Required action: preserve lexical secret paths,
reject symlinked/noncanonical parents, open once with `O_NOFOLLOW`, validate the
opened regular file's owner/mode through `fstat`, and read from that descriptor.
Apply equivalent canonical-parent protection to provisioning and regress final
and parent symlinks.

### OFL-SVC-002-F002 — Major — disk admission checks the container layer, not artifact storage

Evidence: `service/api.py:426` calls `shutil.disk_usage(settings.data_root)`.
The API Compose role mounts only `data_root/db` and `data_root/artifacts`; the
parent remains the read-only image/overlay mount.  A detached container with a
16 MiB artifact tmpfs reported:

```text
data_total 489997189120
artifact_total 16777216
```

Impact: a separate/limited artifact filesystem can cross the low-water mark
while admission and readiness claim space is available, causing active output
failure.  Required action: measure the actual artifact mount for admission and
readiness and regress with distinct mocked/mounted capacities.

### OFL-SVC-002-F003 — Major — supervisor death before PID registration leaves an untracked orphan

Evidence: `service/worker.py:219-244` starts a new process/session before it
reads `/proc` and commits PID/start ticks.  `service/child.py` installs no Linux
parent-death signal.  A process using the same `start_new_session` sequence
survived its supervisor and reported:

```text
orphan_alive_after_parent_exit True ppid 1
```

Impact: a crash in this window leaves a scientific job consuming resources
without a recorded identity; lease recovery may run a duplicate.  Required
action: make the child install `PR_SET_PDEATHSIG` before science and immediately
exit if already reparented, while retaining PID/start-ticks recovery for later
crashes.  Add a real parent-death regression.

### OFL-SVC-002-F004 — Major — `job_events` is not append-only

Evidence: migration `service/database.py:154-164` has no UPDATE/DELETE guard.
A normal application connection deleted the admitted event and returned:

```text
events_after_delete 0
```

Impact: transition/audit history can be silently rewritten, defeating the
stated append-only recovery evidence.  Required action: add SQLite triggers
that abort UPDATE/DELETE and regress both mutations while preserving inserts.

### OFL-SVC-002-F005 — Major — backup reports success for a path its own verifier rejects

Evidence: `service/backup.py:123-133` resolves the destination parent but never
requires it to equal the lexical parent.  A symlink-parent probe returned a
completed path, then `verify_backup` rejected it at lines 208-211:

```text
create_reported /tmp/.../linked-backups/snapshot
BackupError: backup root is unsafe
```

Impact: automation can record a successful backup that cannot pass the required
verification/restore gate.  Required action: reject noncanonical/symlinked
destination parents before creating temporary material and add a regression.

### OFL-SVC-002-F006 — Major — readiness accepts an incompatible worker identity

Evidence: `service/database.py:689-696` selects any recent online heartbeat and
does not compare stored `service_version` or `kernel_version`.  A fresh DB with
versions `0.0.0` and `99.0.0` printed:

```text
incompatible_worker_ready True
```

Impact: API readiness can claim exact work is available while only an old or
wrong Kernel worker is alive.  Required action: require exact accepted service
and Kernel identities in readiness and regress mismatch/stale cases.

### OFL-SVC-002-F007 — Major — restore preserves live sessions and stale execution authority

Evidence: `service/backup.py:253-301` restores SQLite verbatim and validates it,
but never revokes sessions/challenges, marks workers offline, or removes active
child/lease identities.  A live session survived backup/restore:

```text
restored_session_still_valid True
```

Impact: a restored/failover instance can accept old browser authority and can
act on process identities from another instance; a same-host drill risks stale
or duplicate execution semantics.  Required action: transactionally sanitize
ephemeral authority on restore: revoke sessions, delete login challenges, mark
workers offline, clear current jobs, and transition active jobs to explicit
interrupted/cancelled states with events and no child identity.  Regress both
session and active-job restore.

### OFL-SVC-002-F008 — Major — provisioning cannot honor the owner-directed credential policy

Evidence: `service/security.py:101-102` unconditionally rejects credentials
shorter than 12 characters, while the owner explicitly directed one common
credential for password-protected project surfaces.  A detached seven-character
test credential was rejected with `SecretError`.

Impact: the documented provisioning command cannot initialize the authorized
deployment configuration.  Required action: retain the secure 12-character
default, but add an explicit operator acknowledgement flag for the owner-directed
short credential, keep a 1024-byte hard maximum, never put the value in argv,
logs, Git or environment, and document the public-release risk/additional access
layer.  Regress default rejection and explicit opt-in without using the supplied
value.

### OFL-SVC-002-F009 — Minor — the secret-bearing API origin network permits default egress

`deployment/compose.yaml:112-114` defines a normal bridge, not an internal
network.  M9 API requires only DB/artifact access and later inbound traffic from
cloudflared.  Required action: set `origin_net.internal=true`; M14 cloudflared
can join this internal network plus a separate egress network.  Add static
Compose evidence.

### OFL-SVC-002-F010 — Minor — operator failures disclose only an exception class

`service/cli.py:90-92` reduced the real runtime-identity and WAL backup failures
to `operation failed (RuntimeError)` / `(OperationalError)`.  The implementation
drill required a custom traceback container to identify both.  Required action:
emit a stable, allowlisted safe message/code for known service/config/backup/
secret/database failures while retaining redaction for unknown exceptions; test
that raw credentials and tokens never appear.

## Checks that passed

- Strict origin/CORS, login binding, CSRF rotation, owner lookup and body/parser
  attacks in the existing suite passed.
- Idempotent concurrent admission and global one-job claim passed.
- Timeout, cancellation, crash retry, hash/identity tamper and DB-finalize
  failure exposed no downloadable result.
- Real Python 3.14.4/OpenBLAS-12 container preparation reproduced the exact
  frozen anchor; a real exact job and real manifest succeeded.
- Worker/backup network isolation, non-root/read-only/cap-drop/PID bounds and no
  production host port were present.
- No service-to-Kernel reverse dependency, second solver, dotenv load, raw
  supplied credential, Docker socket or frozen scientific edit was found.

## Fix gate

F001–F008 require regressions and resolution before acceptance.  F009–F010 are
small enough to repair in the same pass.  Re-review must rerun every exact probe,
service/Kernel/workflow suites, real container readiness/exact/backup/restore,
source checksums and canonical gfile hash.

## Findings discovered during detached fix re-review

The first detached replay at fix ref `2fc7ff3` intentionally reran the complete
service suite rather than only the new tests.  It exposed three additional
Major races/path issues; the later real-container drill exposed one Minor
configuration gap.  They are part of the same acceptance gate.

### OFL-SVC-002-F011 — Major — cancel can beat child PID registration

The worker committed `running`, spawned a child, and then required the database
state still equal `running` while recording PID/start ticks.  An authenticated
cancel in that window changed the state to `cancel_requested`; registration
raised `StateConflict`, the worker thread exited and the job remained active.
The detached suite reproduced this nondeterministically, then a deterministic
claim/cancel/spawn/register regression fixed the race.

### OFL-SVC-002-F012 — Major — data-root resolution hid symlink configuration

`Settings` resolved `data_root` before the directory safety checks, the same
unsafe pattern found for secret files.  A configured symlink therefore became
an apparently canonical target.  The lexical absolute path must be preserved
and rejected before any child DB/artifact/work directory is created.

### OFL-SVC-002-F013 — Major — cancel can beat success publication

A child can finish after the polling loop but before the final DB transaction.
If cancel commits in that interval, `finish_success` correctly rolls back, but
the generic `StateConflict` branch crashed the worker and left
`cancel_requested`.  The worker must recognize this one authenticated state,
publish no DB/artifact link, finalize `cancelled`, and keep unrelated lease
conflicts fail-closed.

### OFL-SVC-002-F014 — Minor — Compose could not pass the disk threshold

The actual artifact bind mount in the container drill had about 8 GiB capacity,
and the repaired 20 GiB default correctly made readiness false.  The Python
configuration already supported an explicit threshold, but Compose omitted the
name, so a deliberately small test filesystem could not be admitted without
bypassing Compose.  Production retains 20 GiB; Compose now exposes an explicit,
recorded override used only by the temporary drill.
