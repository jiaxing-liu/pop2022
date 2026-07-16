# OFL-DEPLOY-001 — implementation report

## Implemented outcome

M14 has a deployed, rollback-tested beta candidate and a fail-closed Cloudflare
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
| static bundle | 37 files; `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3` |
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
| deployment, container and GEQDSK provenance tests | 113 passed on the final source tree |
| focused F001-F012 adversarial mutations | 16 passed, 79 deselected |
| frontend unit / local Chromium | 65 / 41 passed |
| remote browser gate | TypeScript passes; four preview/production/outage cases enumerate |
| complete repository before F023 | 566 passed, one documented FreeGS environment skip and one stale dotenv-key assertion in 620.17 s; the assertion was repaired and 57 focused tests pass |
| production browser build | 251,570 B raw / 78,969 B gzip eager JavaScript; frozen budget passes |
| local exact and restore exact | both succeeded and independently verified all artifact bytes |
| source immutability | raw POP trees/PDF remain untracked and untouched |
| Cloudflare final inventory | token/Zone/DNS/Pages/Tunnel/config probes pass; one Pages project, healthy task Tunnel, eight DNS records |
| live preview/production | 34 assets, TLS/headers/CORS, same-site exact 8/8 artifacts and final Chromium all pass |
| rollback/restore | Pages rollback, connector outage and full domain/API inverse restored the accepted live state |
| frozen sources / canonical gfile | all 3,618 checksums pass; gfile remains `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

## External state

Cloudflare now serves `https://openfusionlab.com` from the task-created Direct
Upload Pages project and routes `https://api.openfusionlab.com` through the
healthy outbound Tunnel. The canonical deployment is
`924c0ad0-2bbc-4110-ae3d-ca5a5078d96a`. Final redacted inventory SHA-256 is
`04281a25b420221fb795b49320708bb72fd468e8f7c434ec31b3d914b4e42ab7`:
one Pages project, eight DNS records, the healthy task Tunnel, and all read
probes pass. The apex/API CNAMEs are proxied; the original MX/TXT records are
unchanged.

The full inverse was exercised rather than inferred. DNS counts changed 8 → 7
→ 6 while the domain and API records were removed, then 6 → 7 → 8 as API and
domain were restored. Static outage behavior, new promotion journals, final
apex-only CORS, 24/24 container evidence, 34-asset remote validation, an
83.71-second exact protocol journey and an 86.48-second real Chromium journey
all pass after restoration.

## Review outcome

The detached and live repair cycles resolved all 22 Major findings, including
readiness, cookie staging, protected preflight, complete pre-write journals and
inverses, conflict ownership, executable remote browser/outage gates,
cross-origin redirects, exact mounts, real CSP enforcement, official Tunnel
delete shape, canonical Pages identity and post-write canonical races. The local
workflow fix gate passes with zero open Critical/Major finding.

F018–F022 additionally close real Docker-none projection, apex activation
ordering, process-scoped DNS qualification, Cloudflare analytics injection and
warning-qualified exact-browser behavior. F023 closes one stale workflow test.
M14 is accepted with the explicit token-rotation and single-host backup/capacity
limitations recorded in `acceptance.md`. No M15 work has started.
