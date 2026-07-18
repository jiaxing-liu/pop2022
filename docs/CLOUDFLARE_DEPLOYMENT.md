# Cloudflare deployment runbook and validation state

For recurring releases and newcomer handoff, start with
[MANUAL_DEPLOYMENT_UPDATE.md](MANUAL_DEPLOYMENT_UPDATE.md). This document keeps
the detailed one-time Cloudflare transaction and historical validation record;
the companion runbook separates routine frontend and service/Kernel updates and
uses the currently accepted runtime paths and identities.

## Architecture and current decision

OpenFusionLab uses one maintainable Python scientific Kernel. The browser is a
thin static client; it does not contain a TypeScript/WebAssembly scientific
solver. Cloudflare Pages serves the client, while a remotely managed outbound
Cloudflare Tunnel carries only `api.openfusionlab.com` traffic to the local
`api:8000` container. The worker has no network and production Compose publishes
no host port. SQLite, immutable artifacts, credentials, backups and restore
drills remain on explicit campus-host paths outside Git and container layers.

M14 selected Pages Direct Upload before project creation. This avoids a
Git-provider OAuth/CI secret boundary and deploys the already-qualified local
bundle. A future switch to Git integration requires a new Pages project and a
separate migration task.

## Frozen local candidate

| Item | Accepted local value |
|---|---|
| application image | `openfusionlab-equilibrium-service:1.0.0-m14` |
| application image ID | `sha256:27fd25d70a23920ec474735266105720f3310351e4636cc34f16e9950178adc1` |
| application build source | `229befae44150f01668f43e4d1d165a958fdd514` |
| cloudflared | `2026.7.2`, image ID/digest `sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d` |
| Wrangler | `4.111.0`, project-local development dependency |
| Pages asset bundle | 37 files, SHA-256 `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3` |
| local exact smoke | 76.90 s, 8/8 artifacts, manifest `b852719fbe021de04f99c10f6e86a46b91bf17990c99d19bde7696073d37b189` |
| restore exact smoke | 78.96 s, 8/8 artifacts, manifest `69c08b373d938b0266c36c5b3701ebe98f49f707a9d8f1e894dbaa2ffa3ac864` |
| backup | 37 files; online SQLite snapshot plus SHA-256 manifest verified |
| production origin port | none |

The repeated exact operations intentionally use fresh idempotency identities.
Their generated metadata timestamps make content-addressed bundle identities
different; each bundle is independently complete and hash-verified.

## Secret and state locations

The repository `.env` is parsed as literal data by
`deployment.cloudflare_release`; it is never sourced. Private Cloudflare IDs,
rollback configurations, Wrangler state, the Tunnel token, application secret
files and runtime evidence stay below the operator-controlled runtime root
outside Git. Public evidence contains only names needed for review, one-way ID
hashes, status and content hashes.

The Tunnel token file is created atomically with mode `0400`. Before starting
the connector, the operator must set its owner to UID/GID `65532:65532` without
reading or echoing the file. Application password material is separate: only an
Argon2id verifier and a random session pepper are mounted into the API. The raw
password may be kept in the ignored mode-`0600` operator `.env` for automated
qualification, but never enters Compose, a container, evidence, logs, argv or
browser code.

## Required API-token scope

The token must be restricted to the OpenFusionLab account and zone, with:

- Account / Cloudflare Pages / Edit;
- Account / Cloudflare Tunnel / Edit (the current API may label this
  Cloudflare One Connector: cloudflared Write);
- Zone / DNS / Edit, limited to `openfusionlab.com`;
- Zone / Zone / Read, limited to `openfusionlab.com`.

The effective preflight also requires read access to the exact Pages, DNS,
Tunnel and existing Tunnel-configuration endpoints. It does not claim the
absence of unrelated token permissions when Cloudflare does not expose a full
policy response.

The replacement account-owned token passed token, Zone, DNS, Pages, Tunnel and
Tunnel-configuration probes. Final redacted inventory SHA-256 is
`04281a25b420221fb795b49320708bb72fd468e8f7c434ec31b3d914b4e42ab7`:
one Pages project, eight DNS records, and the task-created Tunnel is healthy.
The token was exposed in the operator conversation and has broader permissions
than the minimum release path; it is not a runtime dependency and must be
revoked/rotated to the scoped policy above before M15.

## Preview-first command sequence

All commands run from the repository root using the project environment. Values
in `.env` or secret files must never be added as command-line literals.

1. Build and freeze the exact static bundle:

   ```bash
   npm --prefix web run build
   .venv/bin/python -m deployment.cloudflare_release assets \
     --root web/dist \
     --output output/deployment/web-dist-manifest.json
   .venv/bin/python -m deployment.cloudflare_release verify-assets \
     --root web/dist \
     --manifest output/deployment/web-dist-manifest.json
   ```

   Deployable assets live below a semantic-version namespace such as
   `assets/v1.1.0/`. Bump the web package version whenever deployable bytes
   change so an older immutable cache key can never name a later release.

2. Capture current state and generate the exact plan:

   ```bash
   .venv/bin/python -m deployment.cloudflare_release inventory \
     --env .env \
     --private-output /srv/openfusionlab/runtime/cloudflare/before.private.json \
     --redacted-output output/deployment/cloudflare-before.redacted.json
   .venv/bin/python -m deployment.cloudflare_release plan \
     --private-snapshot /srv/openfusionlab/runtime/cloudflare/before.private.json \
     --output output/deployment/cloudflare-plan.redacted.json
   ```

3. Only when the plan is `ready`, create/reuse the Direct Upload project and
   remote-managed Tunnel, install the exact ingress and retrieve the connector
   credential:

   ```bash
   .venv/bin/python -m deployment.cloudflare_release bootstrap \
     --env .env \
     --private-snapshot /srv/openfusionlab/runtime/cloudflare/before.private.json \
     --plan output/deployment/cloudflare-plan.redacted.json \
     --state-output /srv/openfusionlab/runtime/cloudflare/bootstrap.private.json \
     --redacted-output output/deployment/cloudflare-bootstrap.redacted.json \
     --tunnel-token-file /srv/openfusionlab/runtime/cloudflare/tunnel.token
   ```

   Bootstrap re-reads live state and compares the state fingerprint immediately
   before its first write. Every mutation is atomically journaled. The only
   accepted ingress is:

   ```json
   {
     "ingress": [
       {"hostname": "api.openfusionlab.com", "service": "http://api:8000"},
       {"service": "http_status:404"}
     ]
   }
   ```

4. Set Tunnel-token ownership, point the outside-Git runtime environment at that
   file, and start the connector profile. Production API/worker are already
   running without host ports. Confirm Cloudflare reports the connector healthy
   before DNS promotion.

5. Upload the immutable preview branch:

   ```bash
   .venv/bin/python -m deployment.cloudflare_release deploy-pages \
     --env .env \
     --bootstrap-state /srv/openfusionlab/runtime/cloudflare/bootstrap.private.json \
     --root web/dist \
     --asset-manifest output/deployment/web-dist-manifest.json \
     --branch m14-preview \
     --xdg-config-home /srv/openfusionlab/runtime/wrangler \
     --state-output /srv/openfusionlab/runtime/cloudflare/pages-preview.private.json \
     --redacted-output output/deployment/pages-preview.redacted.json
   ```

   The tracked worktree must be clean. The token appears only in the child
   environment, Wrangler output is suppressed on failure, and the new deployment
   must be uniquely identified by branch, Git commit and its corresponding
   Cloudflare environment (`preview` for `m14-preview`, `production` for
   `main`). Because the approved
   ordering forbids API DNS before the production Pages upload, this branch gate
   validates static bytes/headers/accessibility and the truthful API-offline
   state; it does not invent a temporary API hostname.

6. Run branch-preview asset/header validation in static-only mode:

   ```bash
   .venv/bin/python -m deployment.remote_validation \
     --static-origin https://<deployment>.openfusionlab.pages.dev \
     --api-origin https://api.openfusionlab.com \
     --asset-manifest output/deployment/web-dist-manifest.json \
     --preview \
     --static-only \
     --evidence output/deployment/preview-remote-validation.json
   ```

   Remote validation downloads and hashes every served bundle file and compares
   SPA fallback, CSP/security/cache/robots headers and TLS. Browser checks must
   also confirm the API-offline state is explicit and no stale success appears.
   Before fetching any canonical immutable asset URL, the validator uses an
   attempt-unique query key and waits boundedly for exact bytes. During a Pages
   custom-domain propagation window, the SPA fallback can therefore poison only
   a disposable probe key, never the browser's canonical asset key. Root HTML
   must retain `Cache-Control: public, no-transform`. Cloudflare
   automatic Web Analytics otherwise injects a beacon that violates the frozen
   foreign-origin/CSP gate; edge request analytics does not require that browser
   injection.

   Run the public preview Chromium gate. It uses no credentials and makes no
   authenticated-compute claim:

   ```bash
   .venv/bin/python -m scripts.run_remote_browser_qualification \
     --origin https://<deployment>.openfusionlab.pages.dev \
     --mode preview \
     --output output/deployment/preview-browser.json
   ```

7. Upload `main` but keep it on its noindex immutable `pages.dev` deployment
   origin. Make that exact origin the API's only allowed origin, recreate the
   maintenance API, and re-run the exact smoke from that Origin. The smoke must
   be less than four hours old. Recreate the base no-port API/worker, start the
   connector, and capture the current production topology no more than ten
   minutes before DNS promotion:

   ```bash
   .venv/bin/python -m deployment.container_evidence \
     --evidence /srv/openfusionlab/runtime/evidence/m14-containers.json
   ```

   This evidence fails unless exactly the API, networkless worker and connector
   are running, Docker health is based on complete `/health/ready`, both pinned
   image IDs/build commit match, no host port exists, and every API/worker/
   connector bind mount and network matches the exact allow-list. It also checks
   the application secrets as UID/GID `10001:10001`, mode `0600`, and the Tunnel
   token as UID/GID `65532:65532`, mode `0400`. It records only booleans and an
   allow-listed projection; Docker environment values, host paths and credentials
   are never written.

   Promote API DNS only after both fresh evidence records pass:

   ```bash
   .venv/bin/python -m deployment.cloudflare_release promote-api \
     --env .env \
     --bootstrap-state /srv/openfusionlab/runtime/cloudflare/bootstrap.private.json \
     --production-state /srv/openfusionlab/runtime/cloudflare/pages-main.private.json \
     --local-smoke /srv/openfusionlab/runtime/evidence/m14-local-smoke.json \
     --container-evidence /srv/openfusionlab/runtime/evidence/m14-containers.json \
     --state-output /srv/openfusionlab/runtime/cloudflare/api-promotion.private.json \
     --redacted-output output/deployment/api-promotion.redacted.json
   ```

   `promote-api` also proves that the exact production deployment ID remains the
   Pages project's canonical production, and that its URL equals both the smoke
   Origin and the live container's sole CORS origin. Both API DNS promotion and
   custom-domain association recheck that canonical ID after their write; a
   concurrent rollback leaves the private journal in recoverable `applying`
   state and blocks promotion. Run
   `deployment.remote_validation` against that `pages.dev` origin and public API;
   it checks public readiness separately from a real OPTIONS preflight on
   `/v1/capabilities`. Run `run_deployment_smoke.py` as a Python protocol client;
   it verifies login, exact solve and every artifact byte, but is deliberately
   not called browser evidence. A browser at `pages.dev` cannot send the frozen
   `SameSite=Strict` cookie to `api.openfusionlab.com`, and the cookie must not be
   weakened to make this stage look green.

8. Only after those valid pre-apex protocol gates succeed, associate the apex,
   establish the accepted Pages origin, then use the OFL-DOMAIN-002 addendum
   below to retain root compatibility while making
   `https://equilibrium.openfusionlab.com` primary. Final API CORS is the exact
   two-origin list for root and product subdomain:

   ```bash
   .venv/bin/python -m deployment.cloudflare_release associate-domain \
     --env .env \
     --bootstrap-state /srv/openfusionlab/runtime/cloudflare/bootstrap.private.json \
     --production-state /srv/openfusionlab/runtime/cloudflare/pages-main.private.json \
     --pre-apex-remote output/deployment/main-pages-remote-validation.json \
     --pre-apex-smoke output/deployment/main-pages-api-smoke.json \
     --state-output /srv/openfusionlab/runtime/cloudflare/domain.private.json \
     --redacted-output output/deployment/domain.redacted.json
   ```

   Domain and DNS operations compare all pre/post DNS projections and stop if
   any unrelated record changes. The only accepted address record is one proxied
   apex CNAME to `openfusionlab.pages.dev`; same-name MX/TXT/CAA records remain
   protected. An unowned pre-existing address/alias or different API record is
   never overwritten automatically.

   Then run the complete browser gate from the same-site apex. Chromium enforces
   the deployed CSP during this journey; axe is installed as Playwright test
   instrumentation without enabling `bypassCSP`. The protected
   username/password are loaded from ignored dotenv into the Chromium child
   environment only; they never appear in the command, report, trace or media:

   ```bash
   .venv/bin/python -m scripts.run_remote_browser_qualification \
     --origin https://equilibrium.openfusionlab.com \
     --mode production \
     --env .env \
     --output output/deployment/production-browser.json
   ```

   This gate performs real login, capability/preview, one exact solve, manifest
   and per-file verification, a complete ZIP download, axe serious/critical
   checks and desktop/mobile overflow checks. Stop the connector without
   changing DNS and run the outage mode; the public site must remain usable and
   `/explorer` must expose no plot, export eligibility or stale-success action:

   ```bash
   .venv/bin/python -m scripts.run_remote_browser_qualification \
     --origin https://equilibrium.openfusionlab.com \
     --mode outage \
     --output output/deployment/outage-browser.json
   ```

   If a campus resolver retains a negative cache after authoritative DNS is
   correct, do not change system DNS as part of release qualification. The
   browser runner may use only an unauthenticated loopback HTTP proxy for that
   process; the API hostname remains on the direct bypass list and evidence
   records only the resolution mode. An independent validator may instead use a
   disposable non-root, read-only, capability-free container with container-only
   DNS. Final acceptance still requires a later ordinary system-DNS pass.

## Rollback rehearsal

Every inverse writes its own private `applying` journal before the first external
write. Pages rollback is semantic, not byte comparison. Deploy the accepted
production bundle twice so the second state has a prior successful production
target; then call:

```bash
.venv/bin/python -m deployment.cloudflare_release rollback-pages \
  --env .env \
  --deployment-state /srv/openfusionlab/runtime/cloudflare/pages-main-second.private.json \
  --state-output /srv/openfusionlab/runtime/cloudflare/pages-rollback.private.json \
  --redacted-output output/deployment/pages-rollback.redacted.json
```

Re-run static validation and leave the accepted first deployment canonical. A
preview deployment uses the same command and is deleted only after exact
branch/commit/ID drift checks. A first production upload to a task-created
project is removed through `rollback-bootstrap`; a first production upload to a
pre-existing project is refused because it has no safe prior target.

The API outage rehearsal is a reversible, non-teardown sequence: call
`rollback-api` on the exact task-created record with both `--state-output` and
`--redacted-output`, verify the static site through the outage Chromium mode,
stop/restart the connector, then call `promote-api` again. The command deletes
only the recorded CNAME if its complete live projection and unrelated DNS
baseline still match; any drift stops deletion. A reused pre-existing record is
never automatically removed.

The full teardown inverse has a strict order because each journal verifies the
external state produced by the preceding stage:

1. call `rollback-domain` while the API CNAME still exists; it removes only the
   recorded proxied apex CNAME and task-created Pages association, preserving
   same-name mail/TXT/CAA and all other records;
2. call `rollback-api` after the apex association is gone;
3. reverse the recorded preview/production Pages deployments, leaving the
   accepted prior production target where one exists;
4. stop the connector and call `rollback-bootstrap` last.

Reversing API DNS before the Pages domain would violate the domain journal's
unrelated-DNS baseline and is intentionally rejected. `rollback-bootstrap`
deletes only a task-created Pages project and inactive Tunnel, or restores the
captured prior remote Tunnel ingress. It does not delete the local
SQLite/artifact/backup roots. Restarting and replaying the plan must restore the
accepted deployment and all final smoke evidence.

## Accepted live result

M14 is accepted with limitations. Final evidence records:

- preview `ee9eb3f4.openfusionlab.pages.dev`: 34 served assets and Chromium
  static/offline checks pass;
- production deployment ID
  `924c0ad0-2bbc-4110-ae3d-ca5a5078d96a`: bundle hash matches the frozen
  37-file manifest;
- apex/API remote validation: HTTPS, headers, protected CORS and Kernel 1.0.0
  pass;
- public protocol exact: 8/8 artifacts in 83.71 s;
- final Chromium: same-site login/exact/verified ZIP/axe/responsive checks pass
  in 86.48 s;
- final container evidence: 24/24 checks and apex-only CORS;
- connector outage and API-DNS outage both expose no stale success;
- Pages rollback and the complete domain/API inverse were restored and
  requalified; DNS counts moved 8 → 7 → 6 → 7 → 8 without unrelated change.

Rotate/narrow the conversation-exposed API token and add a physically separate
backup/capacity qualification in M15. M15 has not started.

## OFL-DOMAIN-002 current production addendum

The product origin is now `https://equilibrium.openfusionlab.com`; the root
Pages domain is retained and the client performs an exact fixed-origin redirect
while preserving path, query and fragment. `api.openfusionlab.com` and Tunnel
ingress are unchanged. Production CORS contains exactly the root and product
origins.

The task-specific tool is `deployment.site_domain_migration`. It consumes a
fresh private Cloudflare inventory, emits a redacted hash-bound plan and writes
a private inverse journal before every possible external mutation. It can own
only the exact Pages association and proxied product-subdomain CNAME. Applying
or rolling back with canonical, target, root, API or unrelated-DNS drift fails
closed.

OFL-TARGET-002 predecessor evidence:

- service image `openfusionlab-equilibrium-service:1.2.0-target-artifacts`,
  image ID
  `sha256:c28fea2a3d370d458f628ed4aa4cabe993209bc5e585409ea2385c283f7521ac`,
  Kernel 1.0.0, service 1.2.0 and schema 3;
- final Pages bundle
  `cb1efb6a0abce04edea6f2ae151220f84401bd5dac0c9e8a70e02e7df0ecce39`
  with versioned `assets/v1.1.2/` paths;
- one Pages project, nine DNS records and three pre-existing Tunnel records;
- 24/24 container checks, no host origin port and one networkless worker;
- final target-artifact Chromium: four applicable production tests passed in
  195.93 seconds, including the asymmetric solve, verified coil-current CSV,
  opt-in experimental gfile/metadata, full artifact expansion, axe and
  responsive layout;
- remote validation matched all 34 served assets before canonical immutable
  fetch; the live non-square asymmetric gfile passed FreeQDSK 0.5.2 and eqdsk
  0.8.0 semantic reads;
- connector outage: two applicable tests passed with no stale success;
- online pre-schema-3 backup plus networkless fresh-root restore passed;
- Pages, domain/CNAME and predecessor deployment rollback passed, followed by a
  fresh inventory/plan/journal restoration and repeat live qualification.

The detached review found that early apply/rollback response loss could leave an
unusable `applying` journal. Repair `dba0602` records write intent first and
resumes digest-bound partial apply/rollback journals idempotently. Failure
injection covers domain/DNS create, activation read, DNS/domain delete and
cross-migration journal rejection.

If a later Pages deployment changes the canonical ID after domain activation,
first use that deployment's Pages inverse to restore the canonical ID bound by
the domain journal. Then run the domain inverse. Never edit a private journal or
delete a target record manually to bypass the drift guard.

## OFL-UI-003 accepted live addendum

The current accepted production client is web 1.2.0 at
`https://equilibrium.openfusionlab.com`; API/Tunnel ingress remains
`https://api.openfusionlab.com`. The root domain remains the compatibility
redirect, and final API CORS contains exactly the root and product origins.

Frozen release evidence:

- Pages target bundle
  `a40f15fd3a96610e0551cfa1b4295bdd678b25ee5f3e486732237106a290dc99`,
  47 local manifest files and 44 remotely served/verified files;
- restored Pages deployment `https://6586bde3.openfusionlab.pages.dev`, branch
  `main`, source ref `7cbf21f81656b719fe10d9b12cd9ff369f2aae16`;
- service image `openfusionlab-equilibrium-service:1.3.0-ui003`, image ID
  `sha256:b8dec6a6d9b91f4985d6e84a9be1b9aa8a8c6c51df780919598fa81c3fd7c108`,
  service 1.3.0 and Kernel 1.1.0;
- one Pages project, nine DNS records and three Tunnel records; no DNS/Tunnel
  configuration changed during this release;
- final container evidence 24/24, no host API port, one networkless worker and
  exact two-origin CORS;
- final protocol smoke passed login, preview, exact GEQDSK, manifest and every
  artifact byte in 82.21 seconds;
- final post-rollback Chromium passed four applicable production scenarios in
  269.21 seconds, including English/Chinese, exact response, target no-export,
  Mode A/Mode B gfiles and SI PF-current CSV; connector outage exposed no stale
  success;
- Pages rollback to the accepted predecessor bundle and exact redeployment of
  the target bundle both passed independent remote validation;
- pre-upgrade 421-file backup and non-root networkless fresh-root restore
  passed.

Target-design gfiles remain explicitly experimental fixed-boundary artifacts
with `production_ready=false`. The single-host/single-worker availability and
capacity domain plus off-host backup remain M15 inputs; no M15 work is included
in this release.

## OFL-RSP-004 accepted live addendum

The accepted production client is now web 1.3.1 at
`https://equilibrium.openfusionlab.com`; API/Tunnel ingress remains
`https://api.openfusionlab.com`. No DNS, domain or Tunnel route changed.

Frozen release evidence:

- Pages deployment `https://69e67fc3.openfusionlab.pages.dev`, source ref
  `651b15344987a5bc4fe446774c7a3f4675c9ffa7`, bundle
  `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`;
  49 manifest files and 46 remotely served files match exactly;
- service image `openfusionlab-equilibrium-service:1.4.0-rsp004-r2`, image ID
  `sha256:6d4efb0976c2351fde2ea9876987918db6813d3a22a4772dfaaab3d0ca539331`,
  build ref `c3b43443ca716229bb22803a7520205a8881f3ec`, service 1.4.0,
  Kernel 1.2.0 and schema 4;
- 24/24 container checks pass; the Tunnel container was not recreated; API has
  no host port and the single exact worker has no network;
- production protocol login, preview, exact GEQDSK and all eight artifact bytes
  pass in 82.83 seconds;
- production Chromium reports four applicable passes and two intentional
  mode-skips in 294.94 seconds, covering the real response and target Kernel
  paths;
- 42 historical content-addressed bundles pass version-bound integrity; the
  verified `pre-rsp004-20260718T091020Z` backup contains 661 files; isolated
  schema-4 restore plus exact smoke pass in 76.95 seconds.

The first web-1.3.0 production qualification correctly stopped when the custom
domain served a cached 1,401-byte SPA fallback at a JavaScript URL while the
immutable Pages deployment held the expected 41,652-byte asset. The
Pages-scoped token could not purge Zone cache. No mismatched byte was accepted:
web 1.3.1 rotated the complete asset namespace, preview passed, production HTML
was observed referencing `assets/v1.3.1/`, and only then were immutable assets
requested and requalified. Future releases must retain that ordering and never
reuse an asset namespace for different bytes.

Wider/current-topology calculations remain experimental outside the frozen
radius-`0.02` certificate. Experimental GEQDSK remains
`production_ready=false`; exact-X QPSI and single-host/off-host-backup limits
remain explicit. M15 has not started.
