# OFL-DEPLOY-001 — Cloudflare Pages and outbound Tunnel deployment specification

## Goal

Publish the accepted OpenFusionLab static client at `https://openfusionlab.com`
and expose the existing authenticated Python service at
`https://api.openfusionlab.com` through an outbound-only Cloudflare Tunnel,
while keeping the campus-host origin unexposed, preserving all existing DNS and
local data, and retaining tested rollback paths for both surfaces.

## Context and baseline

- Base ref: `b5e645e7e506e3bce838fbd1b3662af0665ce638`
  (`browser-qualification-v1-accepted`).
- Accepted browser qualification: 12/12 gates, 456 Python tests, 65 browser
  unit tests, 41 Chromium E2E scenarios, 15 Chromium/Firefox qualification
  scenarios and seven digest-pinned WebKit scenarios.
- Frozen scientific artifacts include canonical gfile SHA-256
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`
  and all 3,618 entries in `reference/original_checksums.sha256`.
- Architecture source: ADR-002 and `LOCAL_CONTAINER_ARCHITECTURE.md`: one
  independently callable Python scientific Kernel, one same-image worker,
  same-host SQLite/content-addressed artifacts, a thin static client, and no
  browser scientific implementation.
- Cloudflare source of record is the live account inventory obtained through the
  API after this specification passes. `.env` is parsed as data; only key
  presence is logged, never values.
- Cloudflare's current official documentation says Direct Upload accepts
  prebuilt local assets, cannot later be converted to Git integration, Pages
  custom domains must be associated with the Pages project before relying on a
  DNS record, `_headers` controls static response headers, and Tunnel uses an
  outbound connector rather than a public origin port.

## Scope

In scope:

- Read-only verification of token status/effective endpoint access and a
  redacted inventory of account, zone, Pages, DNS, custom-domain and Tunnel
  state.
- An exact proposed external-state diff and rollback record before every write;
  unrelated DNS, mail, redirects, Workers, zones and account resources are
  immutable for this task.
- A reproducible production Compose topology for API, one worker and
  `cloudflared`, with no published host port, separate local maintenance bind,
  read-only roots, dropped capabilities, bounded resources and secret files.
- Local data/secret/backup provisioning outside Git, one local backup/restore
  drill, image build and container security/readiness checks.
- A pinned development-only Wrangler Direct Upload path. If no compatible Pages
  project exists, create `openfusionlab` with production branch `main`; if it
  exists, preserve its source mode/name and require compatibility before use.
- Build and deploy the exact accepted static bundle first to an immutable preview
  branch, run remote smoke/security/accessibility/performance/outage checks, then
  deploy production and associate `openfusionlab.com` through the Pages domain
  API/workflow before any required apex DNS mutation.
- Create or reuse one remotely managed Tunnel named `openfusionlab-api`, route
  only `api.openfusionlab.com` to `http://api:8000`, terminate all unmatched
  ingress with HTTP 404, and create/update only the exact proxied Tunnel CNAME.
- Verify HTTPS, certificate state, redirects, CSP and security headers, SPA
  routing, compressed/hash-named assets, conservative Pages caching, API CORS,
  cookie/CSRF authentication, exact job/result/download and campus-host outage
  truthfulness.
- Privacy-conscious basic analytics only if its injected script/beacon, data
  handling and CSP effect are explicitly documented and the resulting deployed
  page still passes; otherwise leave analytics disabled and record that choice.
- Versioned operational scripts, redacted evidence, implementation review,
  regression repair, acceptance, tag and handoff.

Out of scope:

- Any change to Solov'ev/Grad–Shafranov physics, numerical algorithms, COCOS,
  signs, units, `2*pi`, QPSI, canonical outputs or the supported current domain.
- A second scientific Kernel, browser-side scientific computation, TypeScript or
  WebAssembly solver implementation.
- Anonymous/unbounded public exact compute, more than one exact worker, paid
  Cloudflare Access/Load Balancing, a traditional public port or a conventional
  remote compute backend.
- Editing/deleting original POP sources, unrelated Cloudflare resources, mail
  records, existing user data or historical deployments.
- M15 independent release qualification; this task only makes the M14 deployment
  candidate and its rollback evidence.

## Requirements and constraints

### Secret and account boundary

- Never source `.env`; a strict loader accepts only simple unique `KEY=VALUE`
  records, rejects interpolation/commands/malformed duplicates, and returns only
  explicitly named keys.
- Tokens, passwords, Tunnel credentials, cookies, CSRF values and secret-file
  contents never appear in Git, command-line literals, process listings,
  evidence, logs, screenshots or final messages.
- The supplied owner password is read through a protected process environment or
  terminal input and immediately converted to an Argon2id verifier; only the
  verifier and a random token pepper are stored outside Git with restrictive
  modes. The literal is never written to a file.
- Token status must be active. Effective probes must establish only the required
  zone, DNS, Pages and Tunnel capabilities. If the API cannot expose the token's
  complete policy, this is stated rather than claiming provable absence of other
  scopes.
- The discovered active zone name must equal `openfusionlab.com`, and account and
  zone IDs must be unique. Any ambiguity or need to touch another zone stops
  external writes.

### External-write and rollback protocol

- Save a redacted, hash-bound before snapshot. IDs are reduced to stable prefixes
  or one-way hashes; record names/types/targets may be retained only where needed
  for an exact DNS rollback, and no secret-bearing fields are retained.
- Before each write, produce a machine-readable plan naming API method/resource,
  expected precondition, intended postcondition and inverse action. Apply with
  optimistic precondition checks and fail closed if live state drifted.
- Pages preview precedes production. Production precedes custom-domain/DNS
  promotion. Tunnel/API is locally healthy before its DNS route becomes active.
- Rollback must restore the prior Pages production deployment or detach only the
  newly added domain/project, restore/delete only the exact changed DNS record,
  restore prior Tunnel ingress or delete only the newly created Tunnel, and stop
  the local connector without deleting data.
- Never use bulk purge/delete, wildcard resource mutation, `docker compose down
  -v`, volume prune, recursive data deletion or destructive Git commands.

### Pages release contract

- Direct Upload is selected because the repository build is already accepted
  locally and no Git-provider OAuth/CI secret boundary has been approved. The
  irreversible per-project source-mode choice is recorded before project
  creation; a future Git-integrated project would use a new migration task.
- Wrangler is exact-version pinned, development-only and invoked with the token
  in its environment. `web/dist` is rebuilt from the accepted source; its file
  manifest and SHA-256 identity are recorded before upload.
- Preview uses a non-production branch alias and receives `X-Robots-Tag:
  noindex`. Production uses the apex as canonical; no `www` behavior is invented
  unless live inventory proves an existing owner policy that must be preserved.
- Static responses enforce at least: CSP, `frame-ancestors 'none'`,
  `X-Content-Type-Options: nosniff`, strict referrer policy, restrictive
  permissions policy and HTTPS transport where Cloudflare supports the header.
  CSP permits only same-origin code/assets and the accepted API connection; no
  `unsafe-eval`, third-party script or hidden analytics origin is permitted.
- Hash-named JS/CSS/font assets may be immutable-cached; HTML, redirects and
  service-status material must revalidate. Cloudflare's Pages defaults are not
  overridden with broad `Cache Everything` behavior.

### Local origin and Tunnel contract

- Production Compose publishes no host port. `cloudflared` and API alone share
  an unexposed bridge with outbound access; the worker has `network_mode: none`.
  The connector receives no database, artifact, Git, Docker socket or application
  authentication secret.
- Pin application base image and `cloudflared` image by digest. All long-running
  services use non-root execution, read-only root filesystems, dropped
  capabilities, `no-new-privileges`, bounded PID/CPU/memory and size-bounded
  `tmpfs`.
- Persistent roots are explicit paths outside the repository and container
  layers. SQLite remains same-host/local. A backup uses the online SQLite backup
  API and immutable artifact manifest; a restore drill uses a fresh root before
  production readiness.
- The API remains protected by its existing session/CSRF/rate-limit layer.
  Allowed CORS origins are exact HTTPS Pages origins; preview origin is added only
  for the preview test and removed or deliberately retained in the final policy.
- Tunnel ingress is exact-hostname first and `http_status:404` last. The DNS
  record is proxied and targets only `<tunnel-id>.cfargotunnel.com`; the origin
  host has no public listener.

### Verification and failure semantics

- Remote tests compare deployed asset hashes/headers. Before apex association,
  they exercise public readiness, the exact protected-route CORS preflight and a
  Python protocol/exact client; they do not claim browser authentication from a
  cross-site `pages.dev` document. After apex association, real Chromium executes
  Home, Explorer, same-site login, preview, exact progress/success and a fully
  verified ZIP download. No prior cached result may be presented as new success.
- A bounded exact production job must be identity-bound to the deployed Kernel
  and accepted response schema. Cancellation/outage tests publish no partial
  artifact.
- `openfusionlab.com` must remain useful when the campus connector is stopped;
  the Explorer reports API unavailable/degraded rather than claiming a result.
- A failed preview, certificate, auth/CORS, Tunnel, exact job, backup/restore or
  rollback test blocks promotion. Existing production is restored when an
  applied change causes failure.
- All network polling has explicit timeouts and bounded retries.

### Staged-hostname clarification (implementation amendment)

The frozen ordering requirements otherwise create a circular preview dependency:
the branch preview cannot exercise the public API before its DNS record exists,
while production must precede DNS promotion. M14 therefore uses three gates
without weakening that ordering:

1. the `m14-preview` branch validates the exact static bundle, Pages headers,
   accessibility and truthful API-offline state with no API DNS record;
2. the `main` bundle is uploaded but remains on its noindex `pages.dev` hostname;
   only then may the exact healthy-Tunnel CNAME be promoted and that exact main
   origin temporarily added to CORS. Pre-apex qualification is deliberately
   limited to static hashes/headers, API readiness, an actual protected OPTIONS
   preflight, and the Python protocol/exact client. The frozen `SameSite=Strict`
   cookie makes a cross-site `pages.dev` browser login invalid evidence;
3. only after those non-browser pre-apex gates pass is `openfusionlab.com`
   associated and CORS reduced to the final apex. The complete real-browser
   login/preview/exact/download journey then runs same-site, followed by a
   connector-outage run that must show no stale success.

Thus a production Pages deployment exists before DNS, but it is not promoted to
the public apex until the same bytes and API have passed every gate that is
valid cross-site. The security cookie is not weakened and no temporary hostname,
Quick Tunnel or additional DNS record is invented.

Immediately before step 2 promotes DNS, a secret-free Docker inspection must be
captured outside Git and be no more than ten minutes old. It must bind the live
API/worker/connector to the pinned image IDs and build commit, prove no host
port, prove worker network isolation and exact connector mounts/networks, and
prove the deployment URL is the API's sole allowed CORS origin. The local exact
smoke must use that same Origin and be no more than four hours old. Historical
green evidence cannot authorize a changed or restarted live topology.

## Physics/numerical contract

No scientific implementation change is permitted. Deployment transports the
frozen contract without reinterpretation:

- Coordinates are right-handed cylindrical `(R,phi,Z)`.
- `psi=R*A_phi=Phi_p/(2*pi)` in Wb/rad; there is no extra `2*pi`.
- `B_R=-(1/R)dpsi/dZ`, `B_Z=(1/R)dpsi/dR`, COCOS 3.
- `pprime_hat=-a_hat`, `ffprime_hat=-b_hat`, and
  `Jphi_hat=-a_hat*R_hat-b_hat/R_hat`.
- Internal arrays are `[Z,R]`; GEQDSK PSIRZ is R-index-fastest.
- Preview is explicitly non-equilibrium. Only exact success may authorize an
  equilibrium/GEQDSK artifact; failed, stale, timed-out, interrupted or cancelled
  jobs never do.
- Independent path A: local live Python Kernel/service/browser qualification and
  canonical checksum replay before deployment.
- Independent path B: remote semantic/API journey, third-party GEQDSK readers,
  asymmetric rectangular samples and immutable deployed asset comparison.

## Design contract

No redesign is authorized. The accepted M10–M13 visual system and responsive
states are deployed byte-for-byte apart from reviewed deployment metadata,
headers and truthful environment status. Remote Chromium smoke checks cover
1440x1024 and 390x844, serious/critical axe results, reflow, same-site login,
verified download and offline truth. Credential-bearing remote runs disable
trace, screenshot and video; frozen asset hashes plus the accepted M13 visual
matrix prove that the deployed code is the reviewed UI. Deployment tooling must
not inject visible branding, analytics widgets or login credentials.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Mandatory specification, implementation, detached attack, repair and acceptance loop. | repository skill |
| Cloudflare REST API | used | Read/diff/apply exact zone, Pages and Tunnel resources without copying third-party code. | official API, 2026-07 docs |
| Wrangler | used | Official Direct Upload client for prebuilt Pages assets; development-only and exact-version pinned. | Cloudflare npm package; version frozen during implementation |
| Docker Compose | used | Reproducible local API/worker/connector topology and security inspection. | Compose 2.40.3 |
| Playwright + axe | used | Remote journeys, outage truth, headers, accessibility and viewport validation. | accepted 1.61.1 / 4.12.1 |
| Cloudflare Web Analytics | used at edge only | Root HTML `no-transform` forbids the automatic browser beacon; request-edge analytics remains available without changing the accepted client/CSP. | official Cloudflare service |
| Cloudflare Access | skipped | Existing application auth/CSRF is accepted and no identity-provider configuration is authorized; Tunnel alone is not treated as auth. | official Cloudflare service |
| Opendesign/Figma plugins | unavailable and not needed | No callable trusted design plugin is exposed and M14 must not redesign accepted pages. | none |
| `imagegen` | skipped | Deployment needs no raster asset and scientific visuals must remain response-derived. | system skill |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| credential disclosure | account compromise | strict loader, environment-only use, redacted exceptions/logs, leak scan and token rotation guidance |
| wrong-account or destructive DNS edit | site/mail outage | unique zone/account check, before snapshot, exact record preconditions, no wildcard/bulk operation, inverse plan |
| Direct Upload source-mode lock | future migration cost | freeze choice before creation and document new-project migration path |
| origin bypass or connector overprivilege | API/data exposure | no host port, outbound-only exact ingress, secret/mount inspection and external port probe |
| stale static/API version pairing | wrong scientific display | immutable asset manifest, Kernel/schema identities, version-mismatch state and production smoke |
| CSP/cache policy breaks app or hides deploy | blank/stale UI | preview public-surface run, final same-site browser run, header assertions, hash-asset-only immutable cache and rollback |
| campus host outage | live compute unavailable | static site remains live and reports explicit API offline/degraded state |
| single-host data loss | loss of job history/artifacts | verified local backup/restore now; physically separate backup remains an explicit M15 release condition |
| exact-job capacity abuse | queue starvation | protected beta auth, one worker, bounded queue/rate/body/disk/deadline controls |
| analytics changes privacy/CSP | undisclosed tracking or broken page | root HTML `no-transform` blocks the browser beacon; retain edge request analytics only |

## Done when

- [x] Specification gate passes before product or external-state changes.
- [x] Strict `.env` parsing, token verification and a redacted before snapshot
      succeed without any secret in Git, logs, command text or evidence.
- [x] Proposed Pages/domain/DNS/Tunnel operations and exact inverse actions are
      recorded before writes, and unrelated live resources remain unchanged.
- [x] Pinned container images build; fresh data init, secret provision, API/worker
      readiness, bounded exact job, backup and fresh-root restore drill pass.
- [x] Production Compose has no host port and the connector has only exact API
      ingress plus 404 fallback; an external origin-bypass probe fails.
- [x] A hash-bound Pages preview passes remote public/static, CSP/header,
      accessibility, reflow and truthful API-offline checks; cross-site browser
      authentication is neither attempted nor claimed.
- [x] Production `https://openfusionlab.com` and
      `https://api.openfusionlab.com` have valid HTTPS and pass asset, SPA,
      CORS/session/CSRF, preview, exact, artifact and GEQDSK checks.
- [x] PSIRZ/order/sign/unit/COCOS/`2*pi` invariants and canonical checksums remain
      unchanged; both independent GEQDSK readers pass.
- [x] Rollback is rehearsed for Pages and Tunnel/DNS without deleting data, then
      the accepted deployment is restored and re-smoked.
- [x] Detached high-risk review attacks secret leakage, DNS scope, origin bypass,
      bad headers/cache/CORS, stale success, outage and rollback; every
      Critical/Major finding is fixed with a regression and re-reviewed.
- [x] M14 docs, work log, handoff, manifest and acceptance gate pass; the accepted
      branch is merged/tagged and M15 has not started.

## Decisions needed

None before read-only account inventory. External writes stop if the token cannot
uniquely identify `openfusionlab.com`, lacks required endpoint access, or live
state conflicts with the exact Pages/Tunnel names above. A physically separate
backup target is intentionally deferred to M15 release acceptance and is not
silently represented by a same-disk copy.
