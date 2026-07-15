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
                    private Docker network only
                                  |
                      +-----------+-----------+
                      |                       |
                    API                    cloudflared
                      |
              SQLite job metadata
                      |
                 exact worker (1)
                      |
              Python scientific Kernel
                      |
             content-addressed artifacts
```

The browser never connects to SQLite, the worker or a host port.  The API is not
published on `0.0.0.0`; `cloudflared` reaches it by service name on an internal
Compose network.  In production the API has no public host port.  A local
maintenance override may bind `127.0.0.1` only.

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
- heartbeat/lease permits crash detection; startup recovery never silently
  marks a partial job successful;
- writes into a job-private temporary directory, verifies scientific success,
  computes hashes, then atomically renames/publishes the artifact manifest;
- supports cooperative cancel between continuation/serialization stages;
- initial concurrency is exactly one.  Scaling is a reviewed capacity change.

### `cloudflared`

- outbound connector only; no Docker socket and no data volume;
- routes only the accepted API hostname to `http://api:8000`;
- token/credentials are injected as a secret and never appear in Compose files,
  logs, screenshots or command arguments;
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
  heartbeat, progress, exact status/errors, Kernel/schema versions;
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
- Login issues a short-lived Secure/HttpOnly/SameSite cookie.  State-changing
  requests require CSRF tokens; CORS allows only exact accepted Pages production
  and preview origins.
- Authentication failures, job admission and downloads are rate-limited and
  audited without storing raw credentials or scientific field arrays.
- Never authorize from `CF-Connecting-IP` alone.  When Cloudflare Access is
  enabled later, validate its signed application token as an additional gate.

## Availability semantics

- Pages stays useful when the campus host is off.
- UI health is `available`, `degraded`, `offline` or `version_mismatch`; it never
  turns a cached prior result into a fresh solve.
- Browser polling uses exponential backoff and a finite timeout; jobs continue
  independently and can be revisited by ID after reconnect.
- Exact API responses include Kernel, schema, model, domain certificate, request
  and result IDs so display/download cannot cross versions silently.
