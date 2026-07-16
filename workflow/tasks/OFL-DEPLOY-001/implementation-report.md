# OFL-DEPLOY-001 — implementation report

## Implemented outcome

M14 has a complete local deployment candidate and a fail-closed Cloudflare
release path. It preserves the accepted architecture: one server-side Python
scientific Kernel, one bounded worker, a thin static browser and no second
TypeScript/WebAssembly solver.

The implementation:

- builds the pinned non-root application image and runs API/worker from
  read-only filesystems with no production host port and no worker network;
- pins cloudflared by version and image digest, permits only
  `api.openfusionlab.com -> http://api:8000`, and uses a 404 catch-all;
- parses `.env` as literal data, suppresses credential-bearing child output,
  journals each Cloudflare mutation before it occurs, and keeps private
  identifiers/configuration/token/Wrangler state outside Git;
- inventories the complete DNS projection plus exact Pages/Tunnel state,
  generates a hash-bound plan, refuses insufficient endpoint access and refuses
  API or unowned apex DNS conflicts;
- uploads a hash-frozen Direct Upload bundle preview-first, independently
  re-downloads every served byte, validates SPA/security/cache/robots/CORS/TLS,
  and binds deployment identity to branch, commit and bundle digest;
- resolves the preview/API ordering without an ad-hoc hostname: static-only
  branch preview, noindex main deployment, pre-apex readiness/protected-preflight
  and Python protocol qualification, then apex association, final CORS reduction
  and real same-site browser authentication;
- requires a fresh self-digesting exact smoke and a ten-minute secret-free
  Docker topology record before DNS promotion. The record proves exact image
  IDs/build commit, current API health, zero host ports, worker isolation,
  exact connector networks/mount and the immutable production Pages Origin as
  the sole CORS origin;
- protects same-name MX/TXT records during Pages association and changes only
  exact A/AAAA/CNAME or API CNAME projections authorized by the operation;
- now journals every Pages/domain/DNS/Tunnel apply and inverse before its first
  external write, and provides drift-safe preview/production Pages, domain, API
  DNS, plan-created project/Tunnel and prior-ingress inverse operations;
- requires exact API/worker/connector bind-mount allow-lists and verifies mounted
  secret type, owner and mode without serializing host paths or secret bytes;
- includes a secret-safe remote Chromium gate for preview, final same-site
  login/preview/exact/verified-ZIP, accessibility/reflow and connector outage.

## Immutable implementation lineage

- Accepted M13 base: `b5e645e7e506e3bce838fbd1b3662af0665ce638`.
- M14 specification: `176a189`.
- Container, secret and release foundation: `229befa`.
- Live smoke contract repair: `bc839fc`.
- Preconditioned Cloudflare release workflow: `3a27721`.
- Initial detached review: `d5731dd` (eight Major findings).
- Repair lineage: `8efac5e`, `4d7342e`, `ec3f759` and final code repair
  `cb1d10cea585c30121afe61fc74811c1645fdfbd`.
- The immutable implementation review target is the commit containing this
  report; its full object ID is recorded in `manifest.json` after this commit is
  created.

No solver equation, numerical tolerance, COCOS convention, sign, normalization,
`2*pi`, current domain, accepted output or original source was changed. The
canonical gfile remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Frozen local runtime evidence

| Evidence | Result |
|---|---|
| application image | `openfusionlab-equilibrium-service:1.0.0-m14`; ID `sha256:27fd25d70a23920ec474735266105720f3310351e4636cc34f16e9950178adc1`; build source `229befae44150f01668f43e4d1d165a958fdd514` |
| cloudflared image | `2026.7.2`; ID/digest `sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d` |
| static bundle | 37 files; `77fb6020f65145c05b09f2ab0e654f5e8f91d290c3c549b92ffb05a0a347a9e3` |
| protected local journey | login/CSRF/capabilities/preview/exact-GEQDSK/download; 76.90 s; queued → running → succeeded; 8/8 artifacts |
| backup | online SQLite plus immutable artifacts; 37 files; complete SHA-256 verification |
| fresh-root restore | integrity/foreign keys/artifacts pass; new exact journey 78.96 s; 8/8 artifacts |
| production topology | API has no host port; worker `network_mode: none`; private data/secrets/evidence outside Git |

The historical local/restore smoke proves the candidate and recovery mechanism.
It deliberately cannot authorize a later public promotion: the promotion loader
now requires a newly sealed smoke using the exact main Pages Origin plus a fresh
live-container record after the connector exists.

## Direct validation before review

| Gate | Result |
|---|---|
| deployment, container and GEQDSK provenance tests | 104 passed in final detached repair tree |
| focused F001-F012 adversarial mutations | 16 passed, 79 deselected |
| frontend unit / local Chromium | 65 / 41 passed |
| remote browser gate | TypeScript passes; four preview/production/outage cases enumerate |
| complete repository | 558 passed, one documented FreeGS environment skip in 614.76 s |
| production browser build | 251,570 B raw / 78,969 B gzip eager JavaScript; frozen budget passes |
| local exact and restore exact | both succeeded and independently verified all artifact bytes |
| source immutability | raw POP trees/PDF remain untracked and untouched |
| Cloudflare read-only inventory | 2026-07-16 recheck: token/Zone/DNS pass; Pages/Tunnel reads HTTP 403 |
| blocked-plan falsification | bootstrap exits before journal, Tunnel-token file or Cloudflare write |
| frozen sources / canonical gfile | all 3,618 checksums pass; gfile remains `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

## External state and blocker

No Cloudflare resource has been mutated. The latest redacted 2026-07-16
inventory has SHA-256
`3f082d38a653310c43e0f0699b78d418d502f9542d7d345a43dc8ddf41595442`;
its blocked plan is
`0cc2340748c4cfae628ba5589bb26c9ec4a100a31f3b07d9e4cdf25574e08e18`.
The supplied token cannot read the Pages or Tunnel APIs, so the exact plan is
blocked. A replacement/reissued token must provide account Pages Edit, account
Tunnel Edit, zone DNS Edit and zone Read limited to `openfusionlab.com`.

This permission gap blocks only live bootstrap/preview/promotion/rollback. It is
not a scientific, local-container or recovery failure, and it is never bypassed
by broadening tolerances or silently editing live DNS.

## Review outcome

The detached repair cycle resolved all twelve Major findings, including
readiness, cookie staging, protected preflight, complete pre-write journals and
inverses, conflict ownership, executable remote browser/outage gates,
cross-origin redirects, exact mounts, real CSP enforcement, official Tunnel
delete shape, canonical Pages identity and post-write canonical races. The local
workflow fix gate passes with zero open Critical/Major finding.

M14 acceptance remains forbidden until the live Cloudflare sequence, remote
exact journey, outage behavior and rollback rehearsal also pass. No M15 work has
started.
