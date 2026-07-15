# Current handoff

## Current milestone

The single-Python-Kernel and local-container architecture gate
`OFL-ARCH-001` is acceptance-tested after detached adversarial review and repair
of six Major findings.  M8—the independently callable Kernel facade, versioned
schemas and golden corpus—is next.  No API, container or web implementation has
started.

## Branch and refs

- Current branch: `codex/single-python-kernel-architecture`.
- Accepted predecessor: `m7-qualified-response-accepted` (`f99c744`).
- Architecture specification: `65576d787350ebd1541f4d1045298f9db183b9b2`.
- Reviewed implementation: `6ff197250aec5b62f19bba2ab65e918d8b2340f6`.
- Architecture repair: `497b8419e460df9b1d58df3dc77e13069a48e757`.
- Review/fix evidence: `ac13be1` / `87933af`.

## Completed

- Accepted exactly one scientific source of truth: an ordinary importable
  Python Kernel with inward-only dependencies.  The browser contains no
  Solov'ev, Green, continuation, topology, profile, Q or GEQDSK implementation.
- Selected Cloudflare Pages for public static content and an outbound Tunnel at
  `api.openfusionlab.com`; the origin has no public host port.
- Selected a local portable service: one API preview cache, one exact-worker
  supervisor, a disposable hard-deadline job child, same-host SQLite WAL and
  immutable content-addressed files outside container writable layers.
- Froze required `Idempotency-Key`, request hash conflicts, queue depth 4,
  per-owner nonterminal limit 2, maximum attempts 2 and one exact execution.
- Froze host-only Secure session cookie, exact credentialed origins, login and
  session CSRF, forwarded-header handling, Argon2id verifier boundary and
  protected initial compute beta.
- Froze non-root/read-only/capability-dropped containers, per-service mounts and
  secrets, online backup, checksum manifests, fresh-root restore and migration.
- Replaced the old browser scientific-port plan across tasks 34–45 and added a
  milestone-specific Kernel/service/design/browser/deployment attack matrix.

## Tests

```text
Architecture checker
PASS: 45 tasks exactly once; one Python Kernel; one exact worker

Focused workflow/architecture suite
16 passed in 0.78 s

Detached F001-F006 repair replay
PASS: all six original attacks no longer reproduce

Complete repository
359 passed, 1 skipped in 580.14 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

The single skip is the documented FreeGS 0.8.2 Python-3.12/NumPy-1.26
compatibility environment.  Canonical gfile SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Architecture review findings

- F001 resolved: exact jobs are supervised disposable processes with monotonic
  deadline, terminate/kill/reap and no partial publication.
- F002 resolved: only API/cloudflared join unexposed `origin_net`; worker and
  backup have no network.
- F003 resolved: idempotency, conflict and initial queue/owner/attempt limits are
  executable requirements.
- F004 resolved: cookie/CORS/CSRF/proxy behavior is implementation-exact.
- F005 resolved: container privilege, mount and secret access is least-privilege.
- F006 resolved: sentinel secret assignments anywhere in supplied architecture
  text fail the checker.

## Known limitations and release blockers

- Exact-X GEQDSK Q remains the documented last-strictly-interior hold.
- Exact changed-current results remain limited to the symmetric 129 by 131 M6
  branch inside the radius-0.02 ellipsoid.
- The current desktop/Tunnel is a single availability domain; Pages must display
  compute offline truthfully when it is unavailable.
- Production requires a configured physically separate/off-host backup target,
  an executed restore/secret-rotation drill and accepted M9 service tests.
- Architecture acceptance is not evidence that the API, database, containers,
  UI or Cloudflare resources already exist.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, qualified domain, preview/equilibrium labels or failure semantics.
- The single Python scientific-Kernel decision without a new reviewed ADR.
- Secret values: never print, commit, log, embed in browser assets or include in
  downloaded cases.

## Next action

Start M8 as a new task/branch from the accepted architecture ref:

1. specify the transport-neutral Kernel facade and stable versioning rules;
2. map existing forward, preview, exact and GEQDSK paths without changing their
   science;
3. define canonical schemas, generated JSON Schema/transport-only TypeScript
   types and migrations;
4. add rectangular success goldens and named failure/version fixtures;
5. prove Kernel import/CLI runs without FastAPI, SQLite, Docker, Cloudflare or
   Node;
6. perform detached contract/provenance/stale-success review and repair.

Do not start M9 API/containers or M10 visual design inside M8.
