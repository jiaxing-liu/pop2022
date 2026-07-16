# Operations, backup, recovery and migration contract

## Operational objective

The local campus host is replaceable.  A failure may interrupt availability, but
must not silently corrupt metadata, publish partial scientific output or make a
new deployment depend on hidden host state.

## Startup and shutdown

Startup order is based on readiness, not merely process creation:

1. validate data-root ownership/free space and secret-file permissions;
2. create/validate SQLite schema and accepted Kernel identities;
3. recover expired job leases to explicit interrupted/requeue states;
4. prepare API preview and mark API ready;
5. start worker admission;
6. start/verify `cloudflared` route.

Graceful shutdown stops admission, marks cancellation intent where requested,
lets the worker supervisor terminate/reap its disposable job child within the
defined grace period, records interruption otherwise, closes SQLite connections
and leaves no downloadable work directory.  `docker compose down` must not
delete data; `down -v`, volume prune and data-root deletion are prohibited
operational commands.

## Backup procedure

1. Create a UTC-stamped empty destination outside the live data root.
2. Check free space and refuse overwrite.
3. Use Python `sqlite3.Connection.backup` to create a consistent live snapshot;
   never `cp` a live WAL database alone.
4. Run integrity/foreign-key checks on the snapshot.
5. Enumerate only completed artifact manifests referenced by the snapshot.
6. Copy immutable artifact directories without following untrusted symlinks.
7. Write sizes and SHA-256 values to `MANIFEST.sha256`, fsync files/directories,
   then atomically mark the backup complete.
8. Record redacted success/elapsed/count/bytes; never log secrets.

Incomplete backups remain labelled incomplete and are not restore candidates.
No automatic retention deletion is enabled in v1.

Application/Tunnel secret files are deliberately excluded from data backups.
Recovery provisions them through a separate encrypted/offline operator channel:
the password verifier may be retained in the database, a new random session
secret invalidates all prior sessions, and a new/revoked Tunnel connector
credential is preferred during host migration.  Raw user passwords are never a
backup artifact.  A restore cannot become externally ready until required
secret files and their restrictive ownership/mode have been verified.

## Restore drill

Before production and after every schema/storage change:

1. create a fresh empty data root;
2. verify every backup manifest hash before extraction;
3. reject absolute paths, `..`, symlinks and duplicate destinations;
4. restore database/artifacts with restrictive permissions;
5. run SQLite integrity/foreign-key checks and application migrations;
6. verify all referenced artifact hashes and absence of unreferenced success;
7. start API/worker without Tunnel on localhost-only maintenance profile;
8. run health, baseline preview, completed-job read/download and one bounded
   test-job round trip;
9. destroy only the drill root after evidence is saved.

Restore is not accepted merely because archive extraction succeeded.

## Host migration

1. build/pin the same image by digest and verify accepted Kernel/goldens;
2. stop new admission, let/cancel the current job and take a final backup;
3. restore into the new host/data root and run the full drill;
4. start one worker and local-only API;
5. add a second Tunnel connector or switch the route only after health passes;
6. verify external API, auth, CORS, preview, exact job and download;
7. retain the old host/data read-only for rollback until acceptance;
8. update redacted instance/connector evidence and then decommission explicitly.

Database and artifact formats are versioned independently from the image.  A
new image may not write an older data root without a tested migration/backup.

## Failure matrix

| Failure | Required behavior |
|---|---|
| campus power/network loss | Pages stays online; API offline; active lease becomes interrupted after expiry; no false success |
| Tunnel loss | local API/worker may continue; UI reports unavailable; reconnect does not duplicate jobs |
| API restart | sessions/jobs persist; preview is re-prepared before readiness |
| worker supervisor crash | lease expires; orphan child/process group is terminated; partial work stays private; deterministic job may be requeued within attempt limit |
| job child timeout/hang | supervisor terminates then force-kills/reaps the process group; terminal named timeout; no automatic retry or publication |
| SQLite busy | bounded retry with jitter, then named service failure; no infinite wait |
| SQLite corruption | stop writes/admission; preserve files; restore last verified snapshot; never auto-create over it |
| disk low/full | reject admission before low watermark; active output fails atomically; never overwrite old artifacts |
| artifact hash mismatch | quarantine/deny download; mark job integrity failure; retain evidence |
| Kernel/schema mismatch | readiness fails and no jobs run; migration or matching image required |
| exact nonconvergence/topology failure | scientific failed state with diagnostics and no GEQDSK |
| client disconnect | job continues; result is retrieved by ID; no implicit cancel |
| cancel request | explicit state transition; cooperative stop; no partial success |

## Monitoring and logs

Minimum metrics:

- API/Tunnel readiness, request latency/status and auth/rate-limit counts;
- queue depth/oldest age, job duration/state/attempt, worker heartbeat;
- preview time, exact time, GEQDSK time, Kernel status/failure name;
- RSS/CPU, data/backup bytes, free space, SQLite WAL/checkpoint/busy counts;
- backup age/result, restore-drill age/result, artifact integrity failures.

Logs use structured UTC events, request/job IDs and redacted error categories.
They exclude passwords/tokens/cookies, request authorization headers, full
scientific arrays and environment dumps.

## Release blockers

- no verified restore drill;
- no physically separate/off-host backup target;
- no tested secret reprovision/rotation procedure after restore;
- API exposed on a public host interface or bypassing Tunnel/auth;
- unbounded queue/job/body/download/disk usage;
- container image not pinned/reproducible;
- stale/partial result can be returned as success;
- migrations cannot be replayed from empty and accepted prior data;
- Cloudflare rollback/diff or campus outage UX is untested.

## M14 local deployment drill (2026-07-16)

The pinned M14 application image and cloudflared image were pulled/built and
inspected successfully. A maintenance-only API bind on `127.0.0.1:8000` ran the
real protected login/CSRF flow, preview, one `exact_geqdsk` job and all eight
artifact downloads. It completed in 76.90 seconds with state
`queued -> running -> succeeded`; every size, descriptor, manifest and SHA-256
matched.

An online backup then verified 37 files. It was restored to a fresh outside-Git
data root, passed SQLite/foreign-key/artifact integrity, started as a separate
API/worker project, and completed a new 78.96-second exact-GEQDSK/download smoke.
The drill project was removed without deleting its data. The real project was
recreated from the base production Compose file and has no host port; its worker
has `network_mode: none`.

Before any future API DNS promotion, the release command requires a fresh
allow-listed Docker inspection: exactly API/worker/cloudflared, pinned image
IDs and application build commit, healthy API, no bound ports, worker network
none, exact connector networks/mount and the immutable production Pages Origin
as the sole CORS origin. It also requires a new self-digesting exact smoke using
that Origin. Historical drill evidence cannot substitute for current topology.

Runtime evidence, private state, backups, restore roots and application secrets
remain outside Git. The same-device backup proves software recovery mechanics,
not disaster recovery; a physically separate/off-host verified target remains
an M15 blocker. Cloudflare external rollback/outage rehearsal also remains
blocked until the Pages/Tunnel-capable token is supplied.
