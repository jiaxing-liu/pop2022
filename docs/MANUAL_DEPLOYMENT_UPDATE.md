# Manual deployment update and operator handoff

This is the recurring operator procedure for the accepted OpenFusionLab
deployment. It complements the one-time Cloudflare transaction record in
[CLOUDFLARE_DEPLOYMENT.md](CLOUDFLARE_DEPLOYMENT.md) and the data-recovery
contract in [OPERATIONS_AND_RECOVERY.md](OPERATIONS_AND_RECOVERY.md).

Use it only after a change has completed the repository workflow gates. Routine
updates do not redesign DNS, replace the Tunnel, alter the deployment
architecture or change frozen physical conventions.

## 1. Deployed architecture

```text
browser
  |
  +-- https://equilibrium.openfusionlab.com
  |     Cloudflare Pages: static React/Vite client
  |
  +-- https://api.openfusionlab.com
        Cloudflare edge -> outbound Tunnel -> api:8000
                                             |
                                             +-- SQLite + immutable artifacts
                                             +-- one networkless worker
                                             +-- one Python scientific Kernel

https://openfusionlab.com is a compatibility redirect to the product subdomain.
```

The browser has no second scientific solver. Pages remains online when the
campus computer or Tunnel is unavailable; the Explorer must then show an API
outage and must not present a stale result as new.

| Component | Location | Normal update | Unchanged during routine update |
|---|---|---|---|
| Static client | Cloudflare Pages Direct Upload | Build, preview, validate, upload `main` | DNS, Tunnel and API |
| API and worker | Campus desktop Docker Compose | New immutable application image | Pages and DNS |
| Scientific Kernel | Python in the same application image | Kernel evidence, then image release | Browser-side implementation |
| Connector | Separate pinned `cloudflared` container | Normally none | Routine UI/service release |
| Data/artifacts | Local bind-mounted runtime root | Online backup and restore drill | Container layers and Git |

## 2. Accepted snapshot and host paths

These are the accepted values on 2026-07-18. They are audit evidence, not
defaults to reuse. Re-inventory live state before every future mutation.

| Item | Accepted value |
|---|---|
| web / service / Kernel | `1.3.1` / `1.4.0` / `1.2.0` |
| database schema | `4` |
| application image | `openfusionlab-equilibrium-service:1.4.0-rsp004-r2` |
| application image ID | `sha256:6d4efb0976c2351fde2ea9876987918db6813d3a22a4772dfaaab3d0ca539331` |
| application build source | `c3b43443ca716229bb22803a7520205a8881f3ec` |
| cloudflared | `2026.7.2@sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d` |
| Pages bundle | `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135` |
| accepted deployment | `https://69e67fc3.openfusionlab.pages.dev` |
| asset manifest | `output/deployment/rsp004r2-web-dist-manifest.json` |
| bootstrap state | `/srv/openfusionlab/runtime/cloudflare/bootstrap-retry.private.json` |
| production upload state | `/srv/openfusionlab/runtime/cloudflare/rsp004r2-pages-main.private.json` |

Run repository commands from
`/home/cloud/software/openfusionlab/equilibrium/pop2022`; use Python at
`/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python`.

| Persistent purpose | Host path |
|---|---|
| data and immutable artifacts | `/home/cloud/software/openfusionlab/equilibrium/runtime/openfusionlab` |
| online backups | `/home/cloud/software/openfusionlab/equilibrium/runtime/openfusionlab-backups` |
| application secrets | `/home/cloud/software/openfusionlab/equilibrium/runtime/openfusionlab-secrets` |
| Compose data file | `/home/cloud/software/openfusionlab/equilibrium/runtime/deployment.env` |
| private Cloudflare state | `/srv/openfusionlab/runtime/cloudflare` |
| Wrangler state | `/srv/openfusionlab/runtime/wrangler` |
| private release evidence | `/srv/openfusionlab/runtime/evidence` |

These directories are not disposable build output. Container replacement must
preserve their mounts and ownership.

## 3. Safety rules

1. `.env` is strict-parsed data. Never execute, print, log, commit or pass its
   secret values on a command line.
2. Never stage the whole worktree. Historical POP trees are intentionally
   untracked; stage each intended tracked path explicitly.
3. Never remove Docker volumes or recursively delete runtime, backup, secret or
   private Cloudflare-state roots.
4. Never reuse a Docker image tag or static asset version for different bytes.
   Record source commit plus image ID or bundle hash.
5. Every upload/promotion/rollback gets unique private and redacted evidence
   filenames. An old journal cannot authorize a new release.
6. Stop on Cloudflare drift, failed readiness, failed artifact hash, active
   jobs, schema incompatibility or a physical-result mismatch.
7. A Git push does not deploy the current site. This Pages project uses Direct
   Upload and cannot be converted in place to Git integration.

## 4. Choose the smallest release lane

| Change | Release lane |
|---|---|
| copy, CSS, React, locale or client-only test | frontend only |
| API/worker behavior with unchanged browser contract | service only |
| Kernel, schema, result or artifact contract | service/Kernel; also frontend if public contract changes |
| database/storage format | service/Kernel plus mandatory backup and fresh-root restore |
| hostname, DNS, Tunnel or Pages source mode | new infrastructure task, not this routine |

For a compatible coupled release, deploy the additive service first, then the
client. If backward compatibility is impossible, write a separate staged
migration specification instead of improvising a simultaneous switch.

## 5. Frontend-only update

### 5.1 Implement and test

Confirm the tracked tree is clean; untracked historical sources may remain.

```bash
git status --short --untracked-files=no
git diff --check
git branch --show-current
git rev-parse HEAD
```

Complete the normal task gates. Bump the web version before producing bytes,
because it names the immutable `assets/v<version>/` namespace:

```bash
cd web
npm version patch --no-git-tag-version
npm ci --ignore-scripts --no-audit --no-fund
npm run contracts:check
npm run i18n:check
npm run test:unit
npm run build
npm run test:e2e
npm run test:parity
cd ..
```

Stage only exact edited paths. The version files are known; inspect
`git status --short`, then add each real edited source path in a separate
explicit command:

```bash
git add -- web/package.json web/package-lock.json
git commit -m "feat(web): describe the release"
```

Merge or fast-forward accepted work to `main`. Production upload requires a
clean tracked tree at that exact commit.

### 5.2 Freeze, preview and qualify the bundle

Use a unique release slug instead of `next-web`:

```bash
PY=/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python

npm --prefix web run build
"$PY" -m deployment.cloudflare_release assets \
  --root web/dist \
  --output output/deployment/next-web-dist-manifest.json
"$PY" -m deployment.cloudflare_release verify-assets \
  --root web/dist \
  --manifest output/deployment/next-web-dist-manifest.json

"$PY" -m deployment.cloudflare_release deploy-pages \
  --env .env \
  --bootstrap-state /srv/openfusionlab/runtime/cloudflare/bootstrap-retry.private.json \
  --root web/dist \
  --asset-manifest output/deployment/next-web-dist-manifest.json \
  --branch m14-preview \
  --xdg-config-home /srv/openfusionlab/runtime/wrangler \
  --state-output /srv/openfusionlab/runtime/cloudflare/next-web-preview.private.json \
  --redacted-output output/deployment/next-web-preview.redacted.json
```

The historical branch name `m14-preview` remains the CLI's accepted preview
contract; production is `main`. Read the URL from redacted evidence and validate
the exact URL rather than guessing it:

```bash
"$PY" -m deployment.remote_validation \
  --static-origin https://PREVIEW_DEPLOYMENT.openfusionlab.pages.dev \
  --api-origin https://api.openfusionlab.com \
  --asset-manifest output/deployment/next-web-dist-manifest.json \
  --preview --static-only \
  --evidence output/deployment/next-web-preview-remote.json

"$PY" -m scripts.run_remote_browser_qualification \
  --origin https://PREVIEW_DEPLOYMENT.openfusionlab.pages.dev \
  --mode preview \
  --output output/deployment/next-web-preview-browser.json
```

Preview failure stops promotion and does not authorize DNS, Tunnel or API
changes.

### 5.3 Upload production and validate

Upload the same frozen `web/dist`, manifest and Git commit:

```bash
"$PY" -m deployment.cloudflare_release deploy-pages \
  --env .env \
  --bootstrap-state /srv/openfusionlab/runtime/cloudflare/bootstrap-retry.private.json \
  --root web/dist \
  --asset-manifest output/deployment/next-web-dist-manifest.json \
  --branch main \
  --xdg-config-home /srv/openfusionlab/runtime/wrangler \
  --state-output /srv/openfusionlab/runtime/cloudflare/next-web-main.private.json \
  --redacted-output output/deployment/next-web-main.redacted.json

# Before requesting any immutable `/assets/...` URL, poll only `/` until the
# returned HTML references the new `assets/vNEW_VERSION/` namespace.  A Pages
# alias may switch after the upload command returns.  Requesting a never-created
# asset through the old deployment can cache the SPA fallback under that asset
# URL.  Never reuse an asset namespace for different bytes; if such a mismatch
# is detected, stop and rotate to a new web patch version rather than accepting
# or overwriting it.

"$PY" -m deployment.remote_validation \
  --static-origin https://equilibrium.openfusionlab.com \
  --api-origin https://api.openfusionlab.com \
  --asset-manifest output/deployment/next-web-dist-manifest.json \
  --evidence output/deployment/next-web-production-remote.json

"$PY" -m scripts.run_deployment_smoke \
  --api-origin https://api.openfusionlab.com \
  --browser-origin https://equilibrium.openfusionlab.com \
  --env .env \
  --exact-request reference/inputs/kernel_v1/exact-geqdsk-zero.request.json \
  --evidence output/deployment/next-web-production-api-smoke.json

"$PY" -m scripts.run_remote_browser_qualification \
  --origin https://equilibrium.openfusionlab.com \
  --mode production --env .env \
  --output output/deployment/next-web-production-browser.json
```

Wait for edge convergence. Acceptance requires exact remote bytes, headers,
readiness/CORS, authenticated protocol, verified downloads, English/Chinese,
current/target workflows, accessibility and reflow as applicable.

### 5.4 Pages rollback

On failure, use the private state made by that exact failed `main` upload. This
restores the prior canonical deployment without changing DNS, Tunnel or API:

```bash
"$PY" -m deployment.cloudflare_release rollback-pages \
  --env .env \
  --deployment-state /srv/openfusionlab/runtime/cloudflare/next-web-main.private.json \
  --state-output /srv/openfusionlab/runtime/cloudflare/next-web-main-rollback.private.json \
  --redacted-output output/deployment/next-web-main-rollback.redacted.json
```

Repeat remote and browser checks against the restored bundle. Preserve both the
failed-release and rollback evidence.

## 6. Service or Python-Kernel update

This lane replaces only `api` and `worker` with one new image. It normally
leaves `cloudflared`, Pages, custom domains and DNS untouched.

### 6.1 Version, science and data gates

- Bump service version for API/worker behavior; bump Kernel version for any
  Kernel request/response, algorithm or scientific-output change.
- Update generated contracts and add new goldens without deleting the accepted
  old corpus.
- Run task-specific unit, regression and convergence tests; use third-party
  GEQDSK readers when relevant.
- Any science change needs independent validation and fresh/detached adversarial
  review.

Minimum integrity commands include:

```bash
PY=/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python
"$PY" -m pytest tests/service tests/kernel tests/geqdsk -q
"$PY" scripts/check_single_kernel_architecture.py
sha256sum -c --quiet reference/original_checksums.sha256
```

Before replacing containers, verify readiness/integrity, confirm zero `queued`,
`running` or `cancel_requested` jobs, make an online backup, verify every hash
and—after every schema/storage change—perform the full fresh-root restore drill
from [OPERATIONS_AND_RECOVERY.md](OPERATIONS_AND_RECOVERY.md).

Compose reads its outside-Git data file directly; the shell does not execute it:

```bash
COMPOSE=(
  docker compose
  --env-file /home/cloud/software/openfusionlab/equilibrium/runtime/deployment.env
  -f deployment/compose.yaml
)

"${COMPOSE[@]}" --profile maintenance run --rm backup \
  backup /backups/pre-next-service-YYYYMMDDTHHMMZ
"${COMPOSE[@]}" --profile maintenance run --rm backup \
  verify-backup /backups/pre-next-service-YYYYMMDDTHHMMZ
"${COMPOSE[@]}" run --rm --no-deps worker integrity
```

Restore only to a fresh outside-Git drill root, never over the live root. The
same-disk drill proves recovery mechanics, but does not satisfy the open M15
off-host-backup requirement.

### 6.2 Build and replace

Choose a never-used tag. Set `OFL_SERVICE_IMAGE` and
`OFL_BUILD_GIT_COMMIT` in the protected `deployment.env`; leave data, backup,
secret, allowed-origin and Tunnel values unchanged. Review only the intended
non-secret values without displaying the file.

```bash
"${COMPOSE[@]}" build api
docker image inspect openfusionlab-equilibrium-service:NEXT_UNIQUE_TAG \
  --format '{{.Id}}'
```

Record tag, image ID, source commit, service/Kernel/schema versions, backup ID
and tests. After zero active jobs and the verified restore drill:

```bash
"${COMPOSE[@]}" stop worker api
"${COMPOSE[@]}" --profile maintenance run --rm init-data
"${COMPOSE[@]}" up -d --no-deps --force-recreate api worker
"${COMPOSE[@]}" ps
```

Do not stop or recreate `cloudflared`. The API healthcheck uses
`/health/ready`; allow its bounded warm-up. On failure, preserve data, logs and
evidence. Never start an older image blindly against a newly written schema.

### 6.3 Qualify the service

```bash
curl --fail --silent --show-error \
  https://api.openfusionlab.com/health/ready

"$PY" -m deployment.container_evidence \
  --app-image openfusionlab-equilibrium-service:NEXT_UNIQUE_TAG \
  --app-image-id sha256:NEW_IMAGE_ID \
  --build-commit NEW_SOURCE_COMMIT \
  --evidence /srv/openfusionlab/runtime/evidence/next-service-containers.json

"$PY" -m scripts.run_deployment_smoke \
  --api-origin https://api.openfusionlab.com \
  --browser-origin https://equilibrium.openfusionlab.com \
  --env .env \
  --exact-request reference/inputs/kernel_v1/exact-geqdsk-zero.request.json \
  --evidence output/deployment/next-service-api-smoke.json

"$PY" -m scripts.run_remote_browser_qualification \
  --origin https://equilibrium.openfusionlab.com \
  --mode production --env .env \
  --output output/deployment/next-service-browser.json
```

Also verify request/result/artifact identities, current/target downloads and two
independent GEQDSK readers when gfiles are affected. A previous success cannot
mask a failed new request.

### 6.4 Data-aware rollback

| Failure point | Safe response |
|---|---|
| Before data migration/write | Restore prior tag/build commit in `deployment.env`, recreate only API/worker, requalify |
| New schema, prior image proven compatible | Roll back only with that explicit compatibility evidence |
| Incompatible schema/storage | Stop writes; preserve failed state; restore verified pre-upgrade backup to a fresh/live replacement root; reprovision required secrets; start prior image |
| Database/artifact integrity failure | Stop admission/writes; never auto-create, delete or overwrite; restore last verified snapshot |

Recovery must revoke stale authority and pass database, artifact, exact-job,
protocol and browser checks. An old container merely starting is not rollback
acceptance.

## 7. Frozen boundaries

Routine releases must not change hostnames, unrelated DNS/mail records, Pages
source mode, Tunnel ingress/credentials, runtime roots, original POP sources,
`reference/original_checksums.sha256`, COCOS 3, `psi=Phi_p/(2*pi)`, signs,
normalization, PF-current direction, `2*pi`, QPSI policy, qualified current
domain or the one-Python-Kernel architecture. Start a new specified task if any
of these truly must change.

## 8. Acceptance and handoff checklist

Update `HANDOFF.md` and task artifacts with:

- base, implementation/fix/acceptance commits and release tag;
- web/service/Kernel/schema versions;
- bundle hash/file count or image tag/ID/source commit;
- backup and restore evidence when data is in scope;
- test counts, duration and explicit environment skips;
- readiness, protocol, artifacts, browser, accessibility and outage evidence;
- deployment/private-state filename or current-container evidence;
- source-checksum and single-Kernel results;
- limitations, rollback state and explicit statement that the next milestone
  has not started.

```text
specification -> implementation -> adversarial review -> fix/re-review
              -> acceptance -> handoff -> stop
```

No credential value belongs here. Load protected credentials through strict
ignored data or a hidden prompt. Rotate disclosed secrets instead of recording
them. If the campus host is unavailable, Pages remains useful while exact
computation is truthfully unavailable; do not create a second unqualified
Kernel as an emergency workaround.
