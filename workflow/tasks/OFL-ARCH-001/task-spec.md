# OFL-ARCH-001 — single Python kernel and local-container architecture

## Purpose

Replace the obsolete browser-scientific-kernel plan after the owner selected a
single independently maintainable Python kernel on the current campus desktop.
This task freezes architecture and revises the 1–45 execution plan before any
API, container, design or browser implementation begins.

The required delivery loop remains:

```text
specification -> implementation -> detached adversarial review
              -> repair/re-review -> acceptance
```

## Frozen inputs

- Accepted M7 ref/tag: `f99c744` / `m7-qualified-response-accepted`.
- Reference host: Intel i5-10400F, 6 cores / 12 threads, 15 GiB RAM, 409 GiB
  currently free NVMe storage, Docker 29.1.3 and Compose 2.40.3.
- M7 measured workload at 129 by 131: prepared preview 0.097 s, exact endpoint
  continuation 110.408 s, exact GEQDSK build/write 5.714/0.031 s, 345.5 MiB
  process peak.
- Cloudflare supplies static delivery, DNS/HTTPS and an outbound Tunnel;
  application state remains on the local host in portable containers/volumes.
- M7/M6 physics, COCOS 3, normalization, signs, `2*pi`, current-domain and
  preview/exact truth labels are immutable.

## Scope in

1. Freeze one Python scientific-kernel source of truth and define hard adapter
   boundaries around it.
2. Choose sync preview versus asynchronous exact/GEQDSK job behavior from the
   measured workload.
3. Choose a minimal local service topology, queue, metadata store, artifact
   store, health, restart, cancellation, quotas and failure semantics.
4. Define persistence, atomic output, online backup, restore drill, migration
   and storage-full behavior.
5. Define Cloudflare Pages/Tunnel/DNS hostnames, origin exposure, CORS,
   authentication and secret boundaries without changing external state.
6. Rewrite remaining milestones and requested-task crosswalk so no
   TypeScript/Rust/WASM/Pyodide scientific duplicate remains.
7. Define an adversarial implementation workflow for kernel, service, UI and
   deployment milestones.

## Scope out

- No API, worker, queue, database, Docker image, Compose stack or frontend code.
- No Cloudflare API call, Pages project, Tunnel, Access policy or DNS mutation.
- No `.env` secret value read or output.
- No UI design, Opendesign/Figma artifact or visual implementation.
- No wider current domain, new free-boundary closure or frozen-physics change.

## Mandatory architecture decisions

### Scientific kernel

- `solver`/the later public Kernel facade is the sole scientific
  implementation.  Browser and HTTP layers may validate/serialize/plot but may
  not reimplement basis functions, Green functions, continuation, topology,
  profiles, QPSI or GEQDSK.
- The Kernel is independently callable without HTTP, Docker, Cloudflare or a
  browser.  Adapters depend inward; Kernel code never imports web/job/database
  modules.
- Golden files compare facade/API semantics to accepted Python artifacts.  They
  replace Python-versus-browser-kernel parity tests.

### Runtime topology

- Cloudflare Pages serves the public static site at `openfusionlab.com`.
- `api.openfusionlab.com` reaches a `cloudflared` container through an
  outbound-only Tunnel.  The API has no public host port; an explicit local
  maintenance profile may bind only `127.0.0.1`.
- One API process owns cached preview state.  One separate exact worker executes
  at most one scientific job concurrently.  Qualification h/h2 sweeps are not
  public interactive jobs.
- Preview is synchronous with a bounded timeout.  Exact equilibrium and GEQDSK
  are asynchronous jobs with queued/running/succeeded/failed/cancel states,
  heartbeats and no preview/stale-result fallback.

### Persistence

- Use same-host SQLite in WAL mode for small job/user/session metadata and a
  durable queue.  Do not add Redis/PostgreSQL until measured contention or
  multi-host requirements justify migration.
- Use an explicit host data root mounted into containers for database,
  content-addressed artifacts and backups.  No persistent result lives in a
  container writable layer or Git working tree.
- API/worker transactions are short; queue claim uses an atomic write
  transaction/lease.  Long scientific work occurs outside a database
  transaction.  SQLITE_BUSY is bounded/retried and then reported, never hidden.
- SQLite stays on the local filesystem; WAL is forbidden on NFS/network mounts.

### Security and availability

- Public documentation/static examples remain public.  Initial live compute is
  a protected beta because one 110-second job can consume most CPU.
- The supplied protected username may be configured, but the password is never
  committed or repeated.  Store an Argon2id verifier/session secret through a
  protected secret file or environment boundary; use Secure/HttpOnly/SameSite
  cookies, CSRF protection, strict CORS and bounded login/job rate limits.
- Tunnel is not authentication by itself.  The origin validates application
  authentication; optional Cloudflare Access must additionally validate its
  token before it can grant trust.
- If the campus host/Tunnel is offline, the static site remains available and
  truthfully reports compute unavailable.  It cannot show an old result as a new
  solve.

## Capacity and operational defaults

- exact-worker concurrency: 1;
- API process count: 1 initially, with a serialized prepared-preview engine;
- exact job deadline: configurable, initial 15 minutes;
- queue length and per-user active-job limits: finite and configuration-bound;
- automatic artifact deletion: disabled until a reviewed retention policy;
- disk low-watermark: reject new exact jobs before writes can exhaust storage;
- container restart: `unless-stopped`, with health checks and dependency
  conditions; `running` leases are recovered explicitly after crashes;
- backup: Python/SQLite online snapshot plus immutable artifact/checksum
  manifest; restore is tested into a fresh data root before production;
- a second physical/off-host backup target is a release requirement, not
  silently satisfied by a second directory on the same NVMe.

## Official-source evidence

- Cloudflare Tunnel creates outbound-only connections and needs no publicly
  routable origin:
  <https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/>.
- A published self-hosted route without Access is public, and Access tokens must
  be validated when Access is used:
  <https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/>.
- Pages custom domains must be associated through Pages before relying on DNS:
  <https://developers.cloudflare.com/pages/configuration/custom-domains/>.
- Compose startup order needs explicit health conditions:
  <https://docs.docker.com/compose/how-tos/startup-order/>.
- Docker persistent data must live in volumes/mounts outside container writable
  layers, with documented backup/migration:
  <https://docs.docker.com/engine/storage/volumes/>.
- SQLite WAL provides same-host reader/writer concurrency, one writer, and must
  not use network filesystems: <https://sqlite.org/wal.html>.
- SQLite online backup creates a consistent live snapshot:
  <https://sqlite.org/backup.html>.

## Done conditions

- ADR, container/data/operations architecture and revised roadmap agree on one
  Kernel and one deployment topology.
- Requested tasks 29–45 each map exactly once to frozen or remaining evidence.
- Every future milestone names implementation, attack, repair and acceptance
  gates; scientific, security, data and visual reviews stay distinct.
- Capacity, queue, authentication, CORS, secret, backup/restore, disk-full,
  cancellation, host-offline and migration behavior are explicit.
- Documentation tests reject reintroduction of a browser scientific kernel,
  Redis/PostgreSQL without evidence, public origin ports, secret literals and
  stale-success fallbacks.
- Detached review finds zero open Critical/Major issue.

## Stop boundary

Accept and merge this architecture milestone, then activate the Kernel-facade /
versioned-contract milestone.  Do not implement that successor inside this
task.
