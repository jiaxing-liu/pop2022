# Local container and service architecture

## Selected topology

```text
                         Cloudflare
 browser --- HTTPS ---> Pages (openfusionlab.com)
    |                       |
    +--- HTTPS ------------> api.openfusionlab.com
                                  |
                       outbound Cloudflare Tunnel
                                  |
                    cloudflared container
                                  |
                    unexposed `origin_net`
                                  |
                                API
                                  |
                 same-host mounted SQLite/files
                                  |
              exact-worker supervisor (1)
                                  |
                   disposable job subprocess
                      |
              Python scientific Kernel
                      |
             content-addressed artifacts
```

The browser never connects to SQLite, the worker or a host port.  The API is not
published on `0.0.0.0`; `cloudflared` reaches it by service name on an internal
Compose network.  In production the API has no public host port.  A local
maintenance override may bind `127.0.0.1` only.

`origin_net` is an internal, unexposed bridge joined only by `cloudflared` and
the API. `cloudflared` alone also joins `edge_net` for outbound internet access;
the API therefore cannot use the connector's egress network. No service
publishes a host port. The worker and backup command use `network_mode: none`
and reach neither the API nor the internet. They coordinate only through
explicitly mounted same-host data.

## Services

### `api`

- same immutable application image as the worker;
- one ASGI process initially, to avoid multiplying the prepared preview cache;
- owns schema validation, authentication/session/CSRF, strict CORS, job
  submission/status/cancel, artifact authorization and bounded sync preview;
- prepares/caches the accepted exact-state frozen-source preview at startup or
  on first use and serializes preview evaluation with a process lock;
- never performs an exact job on a request thread;
- liveness checks process/event-loop; readiness checks schema migration, data
  root writability, accepted Kernel/golden identities and preview preparation.

### `worker`

- same Kernel/image/version as API, different entry point;
- claims one queued exact/GEQDSK job atomically and executes outside a database
  transaction;
- remains a lightweight supervisor and launches every scientific job in a
  disposable child process using a spawn-style entry point; the child receives
  a validated immutable request path and job-private output path, never a DB
  connection or success-publication capability;
- heartbeat/lease permits crash detection; startup recovery never silently
  marks a partial job successful;
- writes into a job-private temporary directory, verifies scientific success,
  computes hashes, then atomically renames/publishes the artifact manifest;
- observes cancel/deadline in the supervisor, first asks the child process group
  to terminate, waits a 10-second grace period, then force-kills and reaps it;
  the hard 15-minute deadline is measured with a monotonic clock and always
  yields a named timeout/interrupted state with no artifact publication;
- cooperative Kernel checkpoints improve cancellation latency but are never the
  only enforcement mechanism; container memory/PID limits and the parent
  process boundary contain native-library hangs or crashes;
- initial concurrency is exactly one.  Scaling is a reviewed capacity change.

### `cloudflared`

- outbound connector only; no Docker socket and no data volume;
- routes only the accepted API hostname to `http://api:8000`;
- the remote-management token is mounted from an operator-only file and read
  with `--token-file`; its value never appears in Compose files, environment,
  logs, screenshots or command arguments;
- the official `cloudflare/cloudflared` 2026.7.2 multi-architecture image is
  pinned to digest
  `sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d`;
- health distinguishes connector process from externally reachable route;
- exact hostname/DNS/Access state is read/diffed and applied only in M14.

### `backup` command service

- not a continuously privileged daemon;
- performs SQLite online backup, closes/checks the snapshot, copies only
  completed immutable artifacts and writes a SHA-256 manifest;
- destination is outside the live data root;
- scheduled by a host timer after the command and restore test are accepted;
- production requires a second physical/off-host destination supplied by the
  owner.  Same-NVMe snapshots are recovery points, not disaster recovery.

## Data layout

An explicit host directory, default example `/srv/openfusionlab`, is mounted at
`/var/lib/openfusionlab`:

```text
/srv/openfusionlab/
├── db/
│   └── openfusionlab.sqlite3
├── artifacts/
│   └── sha256/<first-two>/<full-hash>/...
├── work/
│   └── <job-id>/                 # incomplete, never downloadable
├── locks/
├── logs/                         # structured, rotated, no secrets/field arrays
└── instance.json                 # data/schema/kernel identity, no secrets

/srv/openfusionlab-backups/       # separate mount/path
└── <UTC timestamp>/
    ├── openfusionlab.sqlite3
    ├── artifacts/
    └── MANIFEST.sha256
```

The data root is never placed under the Git repository.  Configuration permits a
different absolute host root for migration.  SQLite and its `-wal`/`-shm` files
must remain on the same local filesystem and in the same mounted directory.

## SQLite queue/state contract

Required tables are conceptually:

- `schema_migrations`;
- `users`/`sessions` (one protected owner initially);
- `jobs` with immutable request hash, kind, owner, state, timestamps, lease,
  heartbeat, progress, exact status/errors, Kernel/schema versions and required
  client `Idempotency-Key`;
- `job_events` append-only transition/audit records;
- `artifacts` with content hash, media/format version, size, path, creation and
  scientific provenance;
- `job_artifacts` immutable associations.

Allowed transitions:

```text
queued -> running -> succeeded
   |         |  \-> failed
   |         \---> cancel_requested -> cancelled|failed
   \--------------> cancelled
```

There is no `running -> succeeded` transition until the atomic artifact manifest
exists and the result says scientific `success=true`.  Unknown/stale leases are
recovered to a named interrupted state and requeued only when the job is proven
idempotent and has no published result.

For exact/GEQDSK submission, `Idempotency-Key` is an opaque 16–128-character
client value and is unique with `(owner, job_kind)`.  The stored canonical
request SHA-256 is immutable.  Retrying the same key and same hash returns the
existing job; the same key with different content returns `409` and creates
nothing.  Admission returns `429` plus `Retry-After` without inserting a job
when a bound is reached.

Database rules:

- WAL, foreign keys and an explicit busy timeout are mandatory;
- WAL is forbidden on NFS/network mounts; database, `-wal` and `-shm` remain on
  one same-host local filesystem;
- one short write transaction claims a job using compare-and-swap state/version;
- no transaction spans a scientific solve or filesystem copy;
- API queries are bounded and close read transactions promptly so checkpoints
  can complete;
- manual/passive checkpoint metrics are observed; unbounded WAL growth is an
  alert/failure;
- schema migrations are monotonic, transactional where SQLite permits, backed
  up first, and tested both forward and fresh-install.

## API workload classes

| Class | Execution | Initial target | Truth |
|---|---|---:|---|
| health/schema/static metadata | API | <100 ms | operational only |
| cached frozen-source preview | API, serialized | <500 ms p95 on host | non-equilibrium; no GEQDSK |
| exact continuation | worker queue | typical <5 min; deadline 15 min | equilibrium only after all M6/M7 gates |
| exact GEQDSK | same exact job or dependent worker stage | exact + export | evidence-bound only |
| h/h2 qualification sweep | offline/admin only | tens of minutes | never public interaction |

Timeout is not failure proof: the worker records a named timeout/interruption and
publishes no equilibrium arrays.  API disconnection does not cancel a job unless
an authenticated cancel request commits the state change.

## Resource policy for current host

- reserve at least 2 GiB RAM and one logical CPU for the OS/Tunnel;
- API memory target <1 GiB, worker memory limit initially 4 GiB;
- exact worker concurrency one; BLAS thread count is pinned/measured to avoid
  oversubscription;
- global queued limit: 4; per-owner nonterminal exact-job limit: 2; maximum execution attempts: 2,
  with an automatic second attempt allowed only after a
  proven infrastructure interruption—not timeout, cancellation, numerical,
  topology or domain failure;
- exact request bodies are initially limited to 1 MiB; later M8 schemas impose
  stricter field/grid bounds.  Artifact responses stream from verified files and
  use an initial 512 MiB per-artifact ceiling;
- reject new exact jobs at a configurable disk low watermark (initial proposal:
  greater of 20 GiB or 10% free);
- request bodies, grid sizes, point counts and artifact downloads have explicit
  bounds inherited from qualified schemas;
- queue/admission rate limits protect a 110-second scientific resource.

## Authentication and network boundary

- Public Pages content does not need login.
- Initial live compute is protected.  The repository contains only variable
  names; the supplied password stays out of Git and is converted to an Argon2id
  verifier.
- Login issues a random session token only in a
  `__Host-ofl_session` cookie: `Secure`, `HttpOnly`, `SameSite=Strict`,
  `Path=/`, no `Domain`, eight-hour absolute and 30-minute idle lifetime.  The
  database stores a digest, not the token; login rotates it and logout revokes
  it.  Expiry does not cancel an already committed job.
- Pages calls the API with credential mode `include`.  Credentialed CORS echoes
  only an exact configured HTTPS production/preview origin, sends
  `Access-Control-Allow-Credentials: true` and `Vary: Origin`, and never uses
  `*`.  Session-bearing endpoints reject missing origins, `Origin: null`,
  suffix/prefix lookalikes and unapproved preflights.
- Login requires an allowed Origin plus a pre-session anti-login-CSRF token.
  Other state-changing methods require `X-CSRF-Token`, a synchronizer value
  bound to and rotated with the session; it is held in browser memory rather
  than local storage.  Logout is state-changing and protected too.
- Authentication failures, job admission and downloads are rate-limited and
  audited without storing raw credentials or scientific field arrays.
- Trust `CF-Connecting-IP`/forwarding metadata only from the local
  `cloudflared` hop and only for audit/rate-limit context; never authorize from
  an IP.  Strip/replace client-supplied forwarding headers.  When Cloudflare
  Access is enabled later, validate its signed application token as an
  additional gate.

## Container privilege and mount contract

- API, worker, backup and `cloudflared` run as fixed non-root UID/GID, with a
  read-only root filesystem, `cap_drop: ALL`, `no-new-privileges`, bounded PID/
  CPU/memory limits and no privileged mode, host PID/IPC, devices or Docker
  socket.  Writable `/tmp` is a size-bounded `tmpfs`.
- API mounts the database directory read/write, completed artifacts read-only
  and only its session/password-verifier secret files read-only.  It cannot
  write the worker work root or backup destination.
- Worker mounts database/work/artifacts read/write and immutable Kernel/config
  data read-only.  It receives no login, session, Cloudflare or backup secret.
- Backup mounts completed artifacts read-only and one backup destination
  read/write; it receives no application/Tunnel credential.  M9 container
  testing proved that online WAL `Connection.backup` fails on a read-only DB
  bind because SQLite must access adjacent `-shm` locking state.  The reviewed
  exception therefore mounts only the DB directory writable while the source
  URI remains `mode=ro`; backup still has no network, secrets or work root.
- `cloudflared` mounts only its connector credential read-only and has no data,
  Git, Docker-socket or application-secret mount.  Secret files are restrictive
  (`0400`/`0440`) and never baked into an image or placed in environment/command
  text visible through routine container inspection.

## Availability semantics

- Pages stays useful when the campus host is off.
- UI health is `available`, `degraded`, `offline` or `version_mismatch`; it never
  turns a cached prior result into a fresh solve.
- Browser polling uses exponential backoff and a finite timeout; jobs continue
  independently and can be revisited by ID after reconnect.
- Exact API responses include Kernel, schema, model, domain certificate, request
  and result IDs so display/download cannot cross versions silently.
