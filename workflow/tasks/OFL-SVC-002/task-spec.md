# OFL-SVC-002 — Local API, job worker, storage, backup, and container boundary specification

## Goal

Provide a production-shaped, locally runnable service boundary around the accepted
Python Kernel: authenticated synchronous preview, durable exact/GEQDSK jobs,
immutable verified downloads, crash-safe SQLite state, a disposable-process
worker, and verified backup/restore tooling.  The service must add no scientific
implementation and must be deployable later behind an outbound Cloudflare Tunnel.

## Context and baseline

- Base branch/ref: `main` at
  `707e55d9425098cd4c8c81d8fcc234d846f92521`.
- Frozen Kernel contract: `solver.kernel` v1 and tag
  `python-kernel-contract-v1-accepted`.
- Frozen topology: ADR-002 and `docs/LOCAL_CONTAINER_ARCHITECTURE.md`.
- Frozen recovery/security boundaries: `docs/OPERATIONS_AND_RECOVERY.md` and
  `docs/DEPLOYMENT_AND_SECRETS.md`.
- Original reference material and the canonical Stage-2.5 gfile remain read-only.

## Scope

In scope:

- A top-level `service` adapter that imports `solver.kernel`, with no reverse
  dependency from the Kernel.
- Strict FastAPI endpoints for liveness, readiness, login-CSRF bootstrap,
  login/logout/session, capabilities, preview, exact job submit/status/cancel,
  and authorized artifact streaming.
- Argon2id password verification loaded only from a protected verifier file;
  database-digested random session tokens, synchronizer CSRF tokens, exact-origin
  credentialed CORS, body bounds, and bounded in-memory abuse controls.
- SQLite WAL schema/migrations for users, sessions, jobs, append-only job events,
  workers, artifacts, and immutable job-artifact links.
- Idempotent admission and atomic claim/finalize transitions with one supervisor,
  a spawn-style disposable child, cancellation, lease recovery, monotonic
  15-minute deadline, 10-second terminate/kill grace, and no partial publication.
- Content-addressed completed artifact storage with request/result/manifest
  correlation and download-time hash verification.
- Online SQLite backup, checksum-manifest artifact snapshot, safe fresh-root
  restore, integrity validation, and an executable restore drill.
- One least-privilege application image, Compose API/worker/backup profiles,
  unexposed origin network, no worker network, and localhost-only maintenance
  override.

Out of scope:

- Cloudflare API/Tunnel/DNS state, `.env` reads, public deployment, UI/product
  design, browser code, TypeScript/WebAssembly, IndexedDB, or static Pages.
- New physics, changes to psi/F/q/Ip/B0 signs or `2*pi`, free-boundary domain
  expansion, a browser solver, a second Kernel, or scientific refactoring.
- Horizontal worker scaling, Redis/Celery, PostgreSQL, multi-user administration,
  retention deletion, and off-host backup scheduling.

## Requirements and constraints

### HTTP and authentication contract

- Public operational endpoints are `GET /health/live` and `GET /health/ready`;
  readiness discloses only named component status and returns 503 if database,
  schema, Kernel identity, storage, or worker heartbeat is unavailable.
- `GET /v1/auth/login-csrf` requires an exact allowed HTTPS `Origin`, creates a
  five-minute one-use pre-session record and sets an HttpOnly/Secure/
  SameSite=Strict/Path=/ `__Host-ofl_login` binding cookie.  The matching raw
  CSRF value is returned once in JSON and remains browser-memory only.
- `POST /v1/auth/login` requires the exact origin, binding cookie and
  `X-CSRF-Token`; successful Argon2id verification consumes the pre-session,
  rotates credentials, and sets only `__Host-ofl_session` with Secure, HttpOnly,
  SameSite=Strict, Path=/, no Domain, eight-hour absolute and 30-minute idle
  expiry.  The database stores keyed SHA-256 digests, never raw tokens.
- `GET /v1/session` returns a session-bound CSRF value to an authenticated exact
  origin.  All authenticated state-changing calls require it in
  `X-CSRF-Token`; logout revokes the session and expires the cookie.
- Credentialed CORS echoes only configured exact HTTPS origins, adds
  `Access-Control-Allow-Credentials: true` and `Vary: Origin`, never `*`, and
  rejects missing/null/lookalike origins on every protected route and preflight.
- Password, verifier, cookies, raw CSRF/session tokens, request authorization,
  and scientific field arrays are never logged.  Authentication and admission
  receive bounded process-local rate limits; persistent production rate limiting
  remains a later capacity/security review item.

### API contract

- `GET /v1/capabilities` exposes the accepted Kernel capabilities plus service
  limits and identities, without preparing an exact state.
- `POST /v1/preview` accepts one strict Kernel v1 `preview` request and is
  synchronous/serialized.  It returns exactly the Kernel response; preview is
  always labelled non-equilibrium and cannot authorize GEQDSK.
- `POST /v1/jobs` accepts only strict Kernel v1 `exact` or `exact_geqdsk` request
  bytes, requires an opaque printable ASCII `Idempotency-Key` of 16–128
  characters, and stores the canonical request and Kernel request SHA-256.
- Same owner/kind/key and same request hash returns the existing job; a different
  hash returns 409 and inserts nothing.  Admission returns 429 with Retry-After
  when global queued jobs equal 4 or owner nonterminal jobs equal 2, and rejects
  if free space is below `max(20 GiB, 10%)`.  A deliberately smaller
  nonproduction filesystem may use an explicit recorded byte threshold; the
  production default is never silently lowered.
- Request bodies are bounded at 1 MiB before parsing.  Unknown fields, duplicate
  JSON keys, NaN/Infinity, paths, wrong operation/version, and non-finite values
  produce diagnostics only and never enqueue.
- Job reads and downloads are owner-scoped.  Cancel is explicit and idempotent;
  disconnect never implies cancel.  Download is allowed only for a succeeded job
  and a verified immutable artifact of at most 512 MiB.

### Queue, child, and publication contract

- SQLite uses `foreign_keys=ON`, WAL, a bounded busy timeout, local filesystem
  validation, short `BEGIN IMMEDIATE` transactions and no transaction across a
  solve or filesystem copy.
- States are `queued`, `running`, `cancel_requested`, `succeeded`, `failed`,
  `cancelled`, `timed_out`, and `interrupted`.  Every transition appends a job
  event; terminal states cannot be resurrected.
- A single worker atomically claims one queued job, sets lease/heartbeat and
  launches a spawn-style child with only immutable request and private output
  paths.  The child receives no DB handle, password/session secret, success
  publication capability, network, or caller-controlled output path.
- The supervisor uses a monotonic 900-second deadline, observes committed cancel,
  terminates the child/process group, waits up to 10 seconds, force-kills/reaps,
  and records a named terminal state.  Timeout, cancellation, scientific failure,
  malformed result, crash, hash mismatch, or partial output publishes nothing.
- Infrastructure interruption may requeue only while attempts are below 2 and
  no result was published.  Timeouts, cancellation and scientific failure are
  never automatically retried.
- On success the supervisor validates the strict Kernel response schema,
  request/result identity, scientific `success=true`, manifest descriptors,
  every file/hash/size, and absence of symlinks/unmanifested files; it then moves
  the directory into content-addressed storage before atomically committing DB
  success.  A database-finalization failure leaves an unreferenced immutable
  directory that is not downloadable and is reported by integrity checks.

### Container and recovery contract

- API and worker use one pinned Python application image as a fixed non-root
  user, read-only root filesystem, `cap_drop: ALL`, no-new-privileges, bounded
  PIDs/CPU/RAM and size-bounded `/tmp`; no service mounts the Docker socket.
- Production Compose exposes no host port.  Only API and later cloudflared join
  `origin_net`; worker and backup use `network_mode: none`.  A separate override
  may publish API on `127.0.0.1` for maintenance tests only.
- Backup uses `sqlite3.Connection.backup`, validates integrity/foreign keys,
  snapshots only succeeded referenced artifact trees, refuses overwrite, hashes
  every output and marks completion atomically.  Restore rejects absolute/parent
  paths, symlinks, duplicate destinations and hash mismatch, then replays schema
  validation in a fresh root.
- The backup opens SQLite using URI `mode=ro`; its DB-directory bind is writable
  only because online WAL readers require adjacent `-shm` locking.  Artifact
  source mounts remain read-only, and backup receives no network, auth secrets,
  work root or source-write API.
- Secret provisioning utilities accept password through `getpass` or stdin and
  write only an Argon2id verifier with restrictive mode.  No supplied password,
  token, or verifier is committed or printed.

## Physics/numerical contract

This infrastructure task does not change or duplicate science.

- Governing definitions and assumptions: all scientific execution delegates to
  `solver.kernel.KernelFacade`; the service validates transport/state only.
- Units and normalization: preserved byte-semantically in Kernel requests and
  responses; no service conversion.
- Coordinate/flux/current/field signs and COCOS: COCOS 3 and frozen Kernel
  convention block pass through unchanged.
- `2*pi` convention: no extra factor; the service performs no flux arithmetic.
- Array axes and ordering: Kernel `(NZ,NR)` and GEQDSK R-fastest semantics are
  preserved; arrays are never reshaped by the service.
- Success and failure semantics: only a validated Kernel success can become a
  succeeded job; all other outcomes have no public artifacts or stale data.
- Independent validation path A: execute identical requests directly through
  `KernelFacade` and through preview/child adapters and compare strict response
  semantics, request hash, truth, conventions and artifact manifest.
- Independent validation path B: inject crashes, delays, cancellation, malformed
  responses, hash changes, DB-finalize failure and stale leases, then prove no
  terminal success or downloadable partial artifact appears.

## Design contract

Not applicable.  M9 has no user interface; M10 will establish product design and
visual/accessibility contracts before browser implementation.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` skill | used | Enforces specification, detached falsification, repair, and acceptance evidence | repository skill |
| FastAPI/Starlette | used | Thin typed ASGI adapter with direct cookie/CORS/test support; no science | project optional dependency, official docs |
| Uvicorn | used | Single-process ASGI runtime for the local container | project optional dependency, official FastAPI deployment docs |
| Python `sqlite3` | used | Same-host WAL queue, transactions and online backup without a second service | Python standard library |
| `argon2-cffi` | used | Argon2id verifier with RFC 9106 low-memory defaults | 25.1.0, upstream docs |
| Docker Compose | used | Reproducible least-privilege local API/worker/backup layout and migration path | host Docker CLI |
| SQLAlchemy | skipped | The fixed, small schema benefits from explicit audited SQL and fewer runtime layers | not installed |
| Redis/Celery | skipped | Would add services and operational failure modes to a one-worker host | not installed |
| Cloudflare tools/API | deferred | External state is explicitly M14 scope | no `.env` read in M9 |
| UI/design skills | deferred | No visual surface exists in M9 | M10 scope |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Duplicate claim/idempotency race | duplicate 110-second solve or wrong result | unique constraints, `BEGIN IMMEDIATE`, concurrency attack tests |
| Crash after files but before DB success | orphan or partial download | content-addressed immutable publication followed by atomic DB finalize; authorization requires DB success |
| Hung native solve | exhausted host | disposable child/process group, monotonic deadline, terminate/kill/reap tests |
| Auth/CSRF/CORS bypass | unauthorized compute/data | exact-origin middleware, binding tokens, digested sessions, negative security matrix |
| SQLite/WAL misuse | corruption or unavailable queue | local-path check, PRAGMAs, short transactions, integrity/checkpoint tests |
| Backup that cannot restore | irrecoverable local state | live backup plus fresh-root restore drill and semantic artifact checks |
| Service mutates science | divergent Kernel or sign/order error | architecture checker, imports audit, direct-vs-adapter goldens |
| Secret disclosure | credential compromise | file-only verifier/pepper, no `.env` access, redaction tests and Git scan |

## Done when

- [x] Fresh-root migration creates the exact schema, WAL/foreign-key/busy-timeout
  rules hold, and concurrent idempotency/claim tests admit or execute once.
- [x] Login-CSRF, Argon2 login, session rotation/expiry/logout, exact CORS,
  CSRF, body bounds, rate limits and owner authorization pass positive and
  adversarial tests without logging secrets.
- [x] Capabilities and preview call only the accepted facade; direct/API preview
  responses agree and remain explicitly non-equilibrium.
- [x] Exact and exact-GEQDSK jobs run through a disposable child; success is
  schema/hash/manifest validated and published once, while crash, timeout,
  cancellation, malformed output, tamper and DB failure publish no download.
- [x] Backup and restore drill succeeds into a fresh root, and corrupted,
  incomplete, symlinked or traversing material is rejected.
- [x] Compose/config inspection proves no production host port, worker/backup
  network isolation, one image, non-root/read-only/no-new-privileges/cap-drop and
  bounded resources; localhost maintenance works when Docker is available.
- [x] Core, service, architecture, workflow, checksum and canonical-gfile tests
  pass; detached review has zero open critical or major findings.

## Decisions needed

None for M9.  A physically separate/off-host backup target and the actual
Cloudflare account/Tunnel state remain explicit release gates for M14/M15, not
reasons to weaken or block the local implementation.
