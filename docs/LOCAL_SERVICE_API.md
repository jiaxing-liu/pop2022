# Local API, worker, storage, and recovery contract

## Status and boundary

M9 wraps the accepted `solver.kernel` v1 facade in a local, production-shaped
service.  It does not contain equations, reshape scientific arrays, convert
units, change COCOS/sign/`2*pi` conventions, or implement a second solver.

The deployment has four roles built from one image:

```text
thin browser / maintenance client
              |
              v
        FastAPI adapter ---- SQLite WAL metadata
              |                       ^
              | job request           | lease/result transaction
              v                       |
      one worker supervisor ----------+
              |
              v
   disposable Python Kernel child --> private work directory
              |
              v verified rename, then DB finalize
   content-addressed artifact store

   backup role: SQLite online snapshot + referenced artifact snapshot
```

Only the API is intended to join the future origin/Tunnel network.  Worker and
backup roles have no network.  `origin_net` is an internal bridge, so the
secret-bearing API has no default egress.  A later `cloudflared` role must use
that bridge for origin ingress plus a separate egress-capable network.
Production Compose publishes no host port; the maintenance override binds only
`127.0.0.1:8000`.

The worker bind-mounts the dedicated data root as one filesystem.  This is a
correctness boundary, not only convenience: `work/` and `artifacts/` must share
one mount so the verified private bundle can be atomically renamed into content-
addressed storage.  The root contains only db/artifacts/work/locks; the worker
still receives no password, token pepper, Tunnel credential or backup target.

The backup role opens the source SQLite URI with `mode=ro` and never issues a
source write transaction.  Its DB directory bind must nevertheless be writable:
an online WAL reader needs SQLite's adjacent `-shm` locking operations, and a
read-only bind fails `Connection.backup` with `unable to open database file`.
Completed artifacts remain read-only.  The backup role is offline, capability-
free, secret-free and has no work-root mount; this narrow mount exception is
required for a consistent online WAL snapshot.

## Installation

Use a project-local environment; never modify the system Python:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test,service]'
```

Runtime versions are pinned in `deployment/constraints.txt`.  The image base is
also digest-pinned in `deployment/Dockerfile`.  The accepted exact-state
certificate was generated and replayed under Python 3.14.4, NumPy 2.5.1 and
SciPy 1.18.0.  The service image freezes that same numerical runtime because a
different CPython/wheel build can produce a numerically valid but byte-distinct
content-addressed anchor, which the Kernel must reject rather than silently
relabel as the qualified state.

The same qualification also freezes `OPENBLAS_NUM_THREADS=12`.  The accepted
anchor was produced with 12 OpenBLAS workers on the current 12-logical-CPU host;
forcing one thread changes last-bit reduction results and therefore changes the
content address even though residual tolerances still pass.  A host migration
must retain this setting or repeat scientific runtime qualification before
changing it.  `OMP_NUM_THREADS`, MKL and NumExpr remain fixed at one.

Provision the password verifier and token pepper outside the repository.  The
command prompts without echo and writes only mode-`0600` protected files.  Both
files must be owned by the runtime UID (`10001` in the frozen image); every
parent component and final file must be real rather than a symlink.  A typical
container deployment first creates the host directory as UID/GID 10001 and then
runs the same offline image interactively:

```bash
sudo install -d -o 10001 -g 10001 -m 0700 /srv/openfusionlab/secrets
docker run --rm --network none -it \
  -v /srv/openfusionlab/secrets:/secrets \
  openfusionlab-equilibrium-service:1.0.0 provision-secrets \
  --verifier /secrets/password.verifier \
  --pepper /secrets/token.pepper
```

The raw password is not an environment variable, container variable, database
field, log field, response field, or Git artifact.  Changing the verifier
fingerprint revokes existing sessions.  The safe default rejects passwords
shorter than 12 characters and all inputs above 1024 UTF-8 bytes.  If the owner
explicitly directs a shorter credential, the operator must additionally pass
`--acknowledge-short-owner-password`; the value still enters only through the
interactive hidden prompt.  The acknowledgement is an explicit risk record,
not a recommendation or a browser/API option.

## Configuration

The API requires these names:

| Name | Meaning |
|---|---|
| `OFL_REPOSITORY_ROOT` | immutable application/reference root |
| `OFL_DATA_ROOT` | data root outside the repository |
| `OFL_ALLOWED_ORIGINS` | comma-separated exact HTTPS origins |
| `OFL_PROTECTED_USERNAME` | initial protected owner name |
| `OFL_PASSWORD_VERIFIER_FILE` | protected Argon2id verifier path |
| `OFL_TOKEN_PEPPER_FILE` | protected random token-pepper path |
| `OFL_DISK_MIN_FREE_BYTES` | explicit artifact-mount low-water override; Compose default is 20 GiB |

The worker/backup loader consumes only repository/data-root and numerical
resource-limit names.  It deliberately does not load authentication-secret
names.  `Settings` never invokes dotenv and never inspects `.env` implicitly.

Frozen defaults are:

- queue depth 4, per-owner nonterminal jobs 2, one global active job;
- two attempts only for proven infrastructure interruption;
- 1 MiB request body, 512 MiB per downloadable artifact;
- 900-second monotonic job deadline and 10-second terminate/kill grace;
- SQLite busy timeout 5 seconds, worker lease/staleness 30 seconds;
- session lifetime 8 hours absolute and 30 minutes idle;
- admission disabled below `max(20 GiB, 10% filesystem capacity)` free space.

## HTTP contract

All `/v1/` responses are `Cache-Control: no-store`.  Every protected request,
including CORS preflight, must supply an exact configured HTTPS `Origin`;
lookalike, missing and `null` origins are rejected.  Credentialed CORS echoes
that exact origin, uses `Vary: Origin`, and never uses `*`.

| Method and path | Authentication | Purpose |
|---|---|---|
| `GET /health/live` | public | process liveness only |
| `GET /health/ready` | public | schema, DB, Kernel, prepared preview, worker heartbeat and storage readiness |
| `GET /v1/auth/login-csrf` | exact origin | one-use five-minute login binding and CSRF token |
| `POST /v1/auth/login` | binding cookie + login CSRF | Argon2id login and session rotation |
| `GET /v1/session` | session | refresh session-bound CSRF token |
| `POST /v1/auth/logout` | session + CSRF | revoke session |
| `GET /v1/capabilities` | session | accepted Kernel identity, enforceable service limits, and validated first-release interactive request metadata |
| `POST /v1/preview` | session + CSRF | serialized Kernel `preview`; never equilibrium/export truth |
| `POST /v1/jobs` | session + CSRF + idempotency key | enqueue compact target `forward`, strict `exact`, or `exact_geqdsk` request |
| `GET /v1/jobs/{id}` | owner session | job state/result diagnostics |
| `POST /v1/jobs/{id}/cancel` | owner session + CSRF | idempotent queued/running cancellation |
| `GET /v1/jobs/{id}/artifact-manifest` | owner session | exact Kernel manifest after complete bundle re-verification |
| `GET /v1/jobs/{id}/artifacts/{path}` | owner session | hash-reverified artifact stream after DB success |

Authentication uses `__Host-ofl_login` and `__Host-ofl_session` cookies with
Secure, HttpOnly, SameSite=Strict, Path=/ and no Domain.  The SQLite database
stores keyed SHA-256 token/CSRF digests, never raw values.  Authentication and
job admission have bounded process-local sliding-window controls; persistent
distributed rate limiting is intentionally deferred because M9 runs exactly one
API process.

`POST /v1/jobs` requires `Idempotency-Key` containing 16–128 printable ASCII
characters.  The same owner/kind/key plus identical canonical request returns
the existing job.  Different content returns 409 and inserts nothing.

The `interactive` member of `GET /v1/capabilities` is non-scientific request
metadata: the single accepted case ID, content-addressed current-domain and exact
anchor IDs, ordered PF group IDs, baseline currents, per-group scales, coupled
normalized radius, no-clipping policy, and exact-GEQDSK qualification flag. At
startup the API cross-checks this member against both the accepted domain record
and trusted zero-preview request and also freezes their IDs/order in code. Any
drift fails service startup rather than allowing a browser to construct an
unqualified request. The browser still obtains every field, geometry, and result
from the Python Kernel; this member contains no response coefficient or solver.

The separate `target_design` capability publishes four trusted forward
families and their editable geometry envelope. Its compact contract is `1.2.0`.
The exact request contains `design`, `numerics` and `export` objects. Numerics
expose integer matching-point count from a per-preset qualified minimum through
200 and only the capability-published `eta` values. Mirrored shared-current
presets start at twice the group count because one full-surface point per group
is rank deficient; independent asymmetric presets retain the square minimum.
The Python Kernel chooses the already qualified direct or overdetermined SVD
least-squares solve; the browser does not select or implement a matrix algorithm.

Experimental GEQDSK is disabled by default. When enabled, `physical_export`
must contain the complete compact scale request rather than a browser-invented
physical configuration. Two modes are accepted: explicit `(R0, B_ref)` and
explicit `(R0, signed target Ip)`. The second derives a positive `B_ref` inside
the Kernel from normalized integrated plasma current and cross-checks the
calculated `CURRENT`; it never substitutes a requested current into the file.
Pressure reference, normalized non-square grid and optional user limiter are
also explicit. COCOS 3, signs, `2*pi`, F branch and Q/validation controls remain
frozen and read-only.

The service reconstructs Kernel v1 from trusted cases and the admitted compact
request. Target forward truth remains `numerically_validated_forward_only` with
`geqdsk_export_allowed=false`; optional files under `experimental_geqdsk/` are
fixed-boundary, non-production artifacts. The worker parent derives the compact
request and resolved physical-configuration identities from the admitted
Kernel request and requires the child response to carry exact provenance plus
exactly the gfile, metadata JSON and component NPZ. An ordinary forward job
must carry none of that optional evidence. Every successful forward response
must include `forward/coil_currents.csv`; when a physical scale is requested its
existing `current_a_if_scaled` column is populated from the central unit
conversion, otherwise the SI column remains blank. Duplicate paths or a missing/extra
optional export fail before bundle installation.

The manifest route is not a database reconstruction. It returns the exact
Kernel-written `manifest.json` only after `Database.bundle_for_job` proves the
owner and `succeeded` state, database operation/request/manifest identity and
descriptor order. `read_verified_manifest` then resolves the canonical
content-addressed directory, rejects links and non-regular files, performs the
same complete artifact-tree verification used by individual downloads, opens
the manifest without following a symlink and rechecks its SHA-256. DB drift,
missing/extra/tampered files, path substitution and storage-root mismatch return
an integrity error; no partial manifest is served.

## Durable job and child-process rules

States are:

```text
queued -> running -> succeeded | failed | timed_out | interrupted
   |          |
   v          v
cancelled  cancel_requested -> cancelled
```

Every transition appends a `job_events` row.  Schema v2 installs SQLite triggers
that abort direct update or deletion of event history.  One short `BEGIN IMMEDIATE`
transaction performs admission, claim, state transition, lease renewal, or
publication; no transaction spans a solve or filesystem copy.

The worker gives a child only the canonical request path, job-private output
path and immutable repository path.  The child has no DB handle, auth secret,
network, arbitrary output path, or success-publication capability.  The parent
validates the strict Kernel response schema, request/state identity,
qualification truth, every descriptor/hash/size and the artifact manifest.

Before importing the scientific Kernel, each production child installs Linux
`PR_SET_PDEATHSIG(SIGKILL)` and checks for the reparenting race.  A worker death
therefore cannot leave an untracked child in the spawn-to-registration window.
The supervisor records both child PID and Linux `/proc` start ticks.  At startup
it may terminate an expired orphan only when both values still match and the PID
is the leader of its isolated process group.  It then clears that identity and
recovers the expired lease.  A mismatched/reused PID is never signalled.  A
child that cannot be proven gone blocks that lease from requeue.

Successful publication is ordered:

1. child writes only in its private attempt directory;
2. parent validates response and the complete artifact tree;
3. tree is atomically renamed under `artifacts/sha256/<prefix>/<manifest>`;
4. one DB transaction inserts descriptors/links and changes state to
   `succeeded`.

If step 4 fails, the job is not successful and nothing is downloadable.  The
full artifact-store audit reports the unreferenced immutable directory for
operator action; it is not silently reused as a result.

## Data layout

```text
OFL_DATA_ROOT/
├── db/openfusionlab.sqlite3       # WAL metadata and queue
├── artifacts/sha256/aa/<sha256>/  # immutable successful bundles
├── work/<job>/attempt-N/           # private, disposable child output
└── locks/                           # reserved local coordination root
```

SQLite WAL is permitted only on a local filesystem; NFS/CIFS/9p/Ceph/SSHFS
mounts are rejected.  Downloads are owner-scoped, require `succeeded`, open with
`O_NOFOLLOW` where available, and recheck full size and SHA-256 before streaming.
The manifest endpoint applies the same owner/state/tree rules before returning
the exact manifest bytes. Browser-side verification and bounded streaming are
specified in `docs/LOCAL_DATA_WORKFLOWS.md` and do not weaken this boundary.

## Operator commands

Direct role commands use explicit environment values and never read `.env`:

```bash
python -m service.cli init-data
python -m service.cli run-worker
python -m service.cli run-api --host 127.0.0.1 --port 8000
python -m service.cli integrity
python -m service.cli backup /srv/openfusionlab/backups/backup-ID
python -m service.cli verify-backup /srv/openfusionlab/backups/backup-ID
python -m service.cli restore \
  /srv/openfusionlab/backups/backup-ID \
  /srv/openfusionlab/restore-drill-ID
```

`integrity` combines SQLite integrity/foreign-key/publication-state validation
with referenced bundle verification and detection of missing, tampered,
misaddressed or unreferenced bundles.

Cold restore deliberately invalidates live authority: all sessions are revoked,
login challenges deleted, workers marked offline, worker/job pointers cleared,
and `running`/`cancel_requested` jobs become explicit `interrupted`/`cancelled`
events.  A restored directory cannot inherit a live cookie, lease, or PID.

Build the image from the repository root:

```bash
docker build -f deployment/Dockerfile \
  -t openfusionlab-equilibrium-service:1.0.0 .
```

On a host where the package proxy is reachable only through host loopback, the
build may require `docker build --network=host ...`; this affects build-time
dependency retrieval only.  It does not enable runtime worker/backup networking.

After setting only local paths, exact origin, username and image name, initialize
and start:

```bash
docker compose --env-file /path/to/private.env \
  -f deployment/compose.yaml --profile maintenance run --rm init-data
docker compose --env-file /path/to/private.env \
  -f deployment/compose.yaml up -d api worker
```

The artifact low-water check is evaluated on the actual artifact bind mount,
not the image overlay or its parent.  Production should retain the 20 GiB
default.  A deliberately smaller test filesystem may set an explicit
`OFL_DISK_MIN_FREE_BYTES` in its private Compose environment; readiness and job
admission expose failure rather than silently substituting another filesystem.

For localhost maintenance only:

```bash
docker compose --env-file /path/to/private.env \
  -f deployment/compose.yaml \
  -f deployment/compose.maintenance.yaml up -d api worker
```

Production must not include the maintenance override.  The later Cloudflare
Tunnel connects to `api:8000` on `origin_net`; the origin remains unpublished.

## Startup and performance behavior

The API eagerly prepares the trusted zero-current preview before it can serve
traffic.  This makes later preview calls fast and makes readiness truthful, but
the initial process start includes the accepted scientific preparation cost.
The measured M7 reference is approximately 110 seconds and 345.5 MiB process
peak for exact preparation on this host; Compose therefore gives the API a
240-second health-check start period.  A prepared preview is about 0.1 seconds.
Exact continuation and exact-GEQDSK remain queued worker operations, never
request-thread work.

## Backup and restore

Backup uses `sqlite3.Connection.backup` against the live WAL database, runs
integrity and foreign-key checks on the snapshot, copies only artifact bundles
referenced by succeeded jobs, verifies them before and after copy, hashes every
output, writes `COMPLETE` last, fsyncs, and atomically installs the backup root.

Restore accepts only a fresh destination.  It rejects incomplete backups,
absolute/parent paths, duplicate destinations, symlinks, nonregular files and
hash mismatch, then runs migrations, SQLite integrity and every referenced
artifact verification in the restored root.  A same-disk backup is an
operational copy, not disaster recovery; a physically separate or off-host
target remains a release gate.

## Verification

```bash
python -m compileall -q service
python -m pytest tests/service -q
python scripts/check_single_kernel_architecture.py
sha256sum -c --quiet reference/original_checksums.sha256
sha256sum output/symmetric_baseline/gfile
```

M9 acceptance additionally requires a real hardened-container startup,
readiness, worker and backup/restore drill plus a detached adversarial review
with zero open Critical/Major findings.
