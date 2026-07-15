# ADR-002: one Python scientific kernel with a thin web client

- Status: Accepted
- Date: 2026-07-16
- Decision owner: OpenFusionLab owner
- Evidence: accepted M7 workload and `OFL-ARCH-001`

## Context

The accepted scientific implementation is Python.  M7 measured 0.097 seconds
for a prepared exact-state frozen-source preview, 110.408 seconds for one exact
nonzero continuation, 5.714 seconds for exact GEQDSK construction and a 345.5
MiB process peak on the available 6-core/15-GiB campus desktop.

The old plan proposed a second scientific implementation in TypeScript,
Rust/WASM or Python-in-browser.  That would duplicate the most failure-sensitive
parts of the system—elliptic Green functions, nonlinear continuation, topology,
COCOS/sign/`2*pi`, Q and GEQDSK—and require every correction to be made and
requalified twice.  The owner explicitly prefers one maintainable independent
Kernel.

## Decision

OpenFusionLab will maintain exactly one scientific source of truth: a Python
Kernel callable as an ordinary library.  HTTP, job, database, plotting and web
code are adapters around it.  The initial browser performs no scientific solve;
it renders server-returned arrays, validates transport schemas, manages local
UI state and downloads server-generated scientific artifacts.

The Kernel must remain importable, testable and callable without HTTP, Docker, Cloudflare or a browser.
Dependencies point inward: neither solver modules nor
the public Kernel facade may import an API, queue, database, container or UI
adapter.

The public static site is delivered by Cloudflare Pages.  A local containerized
API and one-concurrent-job worker run on the campus desktop.  Cloudflare Tunnel
connects `api.openfusionlab.com` to the internal API using an outbound-only
connector, without opening a campus inbound port.

Prepared frozen-source preview requests may be synchronous.  Re-equilibrated
exact solves and GEQDSK are asynchronous jobs.  No exact failure falls back to
preview or a prior result.

Local persistence uses same-host SQLite WAL for small metadata/queue state and a
content-addressed filesystem artifact store.  A reviewed migration interface
keeps storage replaceable; Redis/PostgreSQL are deliberately deferred.

## Kernel boundary

```text
validated Python Kernel
  <- transport-neutral facade
       <- CLI
       <- API adapter <- SQLite job store <- exact worker
       <- qualification scripts

Cloudflare Pages thin client -> HTTPS API -> Cloudflare Tunnel -> API adapter
```

Allowed browser work:

- schema validation and version negotiation;
- plotting, zoom/pan, table formatting and unit labels;
- IndexedDB storage of imported cases/API result references;
- packaging already-returned non-scientific presentation assets.

Forbidden browser duplication:

- Solov'ev basis/constraints, Green integration or PF matching;
- frozen-source or exact topology/LCFS computation;
- profiles, Q, SI normalization, CURRENT or GEQDSK construction;
- changing scientific success/failure or export permissions.

## Consequences

Benefits:

- one correction and qualification path for physics;
- the independently callable Kernel remains usable outside the website;
- low browser bundle/startup cost and no WASM/Pyodide compatibility matrix;
- the campus host has ample memory for one API preview cache plus one exact
  worker, with conservative concurrency.

Costs:

- live compute depends on campus power/network/Tunnel availability;
- exact jobs are queued and take roughly two minutes, not instantaneous;
- operating a protected origin, job lifecycle, backups and monitoring is now
  part of the product;
- the public static site must visibly distinguish offline, preview and exact
  states.

## Rejected alternatives

1. **Two scientific kernels (Python plus TypeScript/WASM):** rejected for
   maintenance and common-error risk.
2. **Pyodide in the browser:** rejected for startup/memory/dependency burden and
   continued duplicate runtime qualification.
3. **Cloudflare Worker scientific compute:** rejected because the measured exact
   work is long-running and memory-intensive.
4. **Traditional public port forwarding:** rejected; Tunnel provides outbound
   origin connectivity without a routable campus IP.
5. **Redis plus PostgreSQL at first release:** rejected as unnecessary for a
   single exact worker and one-host queue; migration remains possible.
6. **Preview-only static product:** rejected because it cannot claim a
   re-equilibrated LCFS or exact GEQDSK.

## Revisit triggers

Reconsider only with measured evidence:

- more than one host or exact worker is required;
- SQLite lock/queue latency violates an accepted budget;
- public demand requires horizontally scalable compute;
- campus availability cannot meet the published service level;
- a portable Kernel technology can consume the same implementation rather than
  duplicate it.

Any reconsideration is a new high/critical task and may not silently change
physics, result truth labels or stored formats.
