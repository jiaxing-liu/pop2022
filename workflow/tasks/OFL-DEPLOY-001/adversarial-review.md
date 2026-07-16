# OFL-DEPLOY-001 — detached adversarial review

## Review target and independence

- Immutable implementation target:
  `4d7a75179b47c7252a39c32f8f0587e068337ec4`.
- Detached worktree: `/tmp/openfusionlab-m14-review-4d7a751`.
- Reviewer role: deployment-transaction, DNS-ownership, browser-security,
  origin-isolation and evidence-integrity adversary.
- The review worktree remained clean. Findings were reproduced with read-only
  source inspection and disposable `/tmp` evidence; no Cloudflare write or live
  DNS change occurred.

The detached baseline replay passed all 61 deployment tests. A secret scan of
all 566 tracked files found zero occurrence of the active Cloudflare token. The
review then ignored those green results and reconstructed each external-write,
browser-cookie, readiness and rollback claim from first principles.

Cloudflare's current official API documentation confirms the implemented Pages
rollback endpoint and remote Tunnel configuration/token endpoints. Its Pages
documentation also confirms absolute `_headers` URL rules/placeholders and that
an apex custom domain is represented by a CNAME to the project `pages.dev`
hostname. The review found no endpoint or `_headers` syntax error in those
parts. Relevant primary references:

- <https://developers.cloudflare.com/api/resources/pages/subresources/projects/subresources/deployments/>
- <https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel-api/>
- <https://developers.cloudflare.com/pages/configuration/headers/>
- <https://developers.cloudflare.com/pages/configuration/custom-domains/>

## Replayed and adversarial evidence

| Attack | Detached result |
|---|---|
| baseline deployment suite | 61 passed |
| active-token leak scan | 566 tracked files, zero token matches |
| incompatible existing local-config Tunnel | release plan incorrectly returned `ready` and proposed creating Pages first |
| existing unrelated API CNAME | release plan incorrectly returned `ready` with no blocker |
| cross-origin `/explorer` and asset redirects serving identical bytes | remote validator incorrectly returned success |
| API container with writable `/var/run/docker.sock` mount | current-container evidence incorrectly returned success |
| real API `/health/ready` with an allowed Origin | 503 correctly reported not-ready, but no CORS headers, contradicting the remote validator's required headers on this public route |
| Compose readiness trace | Docker health checks only `/health/live`; `cloudflared` therefore may start before worker/Kernel/storage readiness |
| external-write journal trace | only bootstrap journals before writes; Pages upload, domain/DNS promotion and both rollbacks publish evidence only after mutation |
| remote browser qualification trace | no executable remote Pages/outage/login/accessibility harness exists; only runbook prose |

## Findings

### OFL-DEPLOY-001-F001 — Major — open

**The promotion topology treats process liveness as complete service
readiness.** Compose marks the API healthy using `/health/live`, and
`cloudflared` depends on that health. The container evidence then calls the same
Docker state `api_healthy`. A live process with a missing/incompatible worker,
unprepared preview, failed storage or database readiness can therefore satisfy
the local promotion gate.

Repair must make the production health check use `/health/ready`, retain a
separate liveness endpoint for restart diagnosis, and add a regression proving
not-ready worker/Kernel/storage cannot authorize connector start or evidence.

### OFL-DEPLOY-001-F002 — Major — open

**The claimed full authenticated pre-apex browser journey is impossible under
the frozen cookie policy.** A `*.pages.dev` document and
`api.openfusionlab.com` are cross-site. The API deliberately issues
`__Host-...; SameSite=Strict` cookies, and the browser client uses credentialed
fetch. Strict cookies are not sent on cross-site fetch even with
`credentials: include`; a Python HTTP client smoke does not emulate that browser
rule. Weakening the cookie to `SameSite=None` would violate the accepted
security boundary and can still be blocked by third-party-cookie policy.

Repair must keep `SameSite=Strict`, reclassify the pre-apex checks as static,
readiness/preflight and Python protocol/exact checks, associate the apex only
after those pass, then run the complete real-browser auth/preview/exact/download
journey from the same-site final apex. Do not invent a temporary DNS hostname.

### OFL-DEPLOY-001-F003 — Major — open

**Remote CORS validation checks the wrong endpoint.** The service intentionally
applies credentialed CORS only to protected `/v1/*`; `/health/ready` is public.
`remote_validation.py` nevertheless requires allow-origin and
allow-credentials on `/health/ready`, so a correct live service fails while the
actual protected-route preflight is never tested.

Repair must validate readiness semantics independently, issue a real OPTIONS
preflight to a protected endpoint with the exact Origin/method/headers, and
check its credentialed CORS response. Add success and mutation regressions.

### OFL-DEPLOY-001-F004 — Major — open

**The advertised mutation journal and inverse-operation coverage is incomplete.**
`deploy-pages`, `promote-api`, `associate-domain`, `rollback-pages` and
`rollback-api` write external state before any durable applying journal. A crash
can leave a deployment/domain/CNAME added or removed with no authoritative
rollback state. There is no executable inverse for a plan-created Pages
project, plan-created Tunnel, prior Tunnel ingress or plan-created Pages domain.

Repair must journal exact before/intent state atomically before every write,
update the same private state after verification, implement fail-closed
bootstrap and domain inverses, and journal rollback attempts themselves. Every
inverse must refuse drift and preserve unrelated DNS/data.

### OFL-DEPLOY-001-F005 — Major — open

**Several known live conflicts are detected only after earlier writes, or not
owned exactly.** `build_release_plan` returned `ready` for an incompatible
local-config Tunnel and for an unrelated existing API CNAME. Bootstrap could
create the Pages project before rejecting that Tunnel. Existing Pages-domain
membership suppresses the apex conflict blocker without requiring the exact
proxied CNAME target `openfusionlab.pages.dev`; association also exempts all
apex address records without proving the final one is the Pages-owned CNAME.

Repair must validate compatible Pages/Tunnel ownership, valid Tunnel identity,
exact existing API CNAME target and exact reused Pages apex CNAME before any
write. Domain postconditions must require the single expected proxied CNAME and
must keep MX/TXT/CAA and all unrelated records unchanged.

### OFL-DEPLOY-001-F006 — Major — open

**Remote browser and outage acceptance is prose, not an executable gate.** The
repository has local mocked/live browser qualification and Python deployment
smoke, but no runner that targets the actual Pages origin, performs real final
login/session/preview/exact/download, runs accessibility/overflow checks, or
proves connector outage cannot display stale success. Consequently the stated
preview/production/outage done conditions cannot produce deterministic
machine-readable PASS/FAIL evidence.

Repair must add a strict remote Chromium runner with exact host/mode validation,
secret-safe password input, final same-site authenticated journey, static-only
offline journey, accessibility/reflow assertions and atomic evidence. Live
execution remains blocked until Cloudflare scope is available.

### OFL-DEPLOY-001-F007 — Major — open

**The remote static validator accepts cross-origin redirects for deep links and
assets.** A detached mutation returned the frozen bytes and accepted headers
from `attacker.invalid` as the final `/explorer` and JavaScript asset URLs; the
validator still returned success because only the root final URL was checked.

Repair must require every deep-link and asset final URL to equal the exact
requested Pages URL, and add the reproduced cross-origin redirect regression.

### OFL-DEPLOY-001-F008 — Major — open

**Live-container evidence validates the connector mount but not API/worker
mounts.** A container with an additional writable Docker-socket mount passed all
checks. Image/read-only-rootfs identity does not neutralize a dangerous bind
mount, and the release report explicitly claims mount inspection.

Repair must require the exact allow-listed API and worker mount destinations,
read/write modes and no extras. It should verify secret-file source type/mode
without persisting host paths or secret contents, and add Docker-socket/extra
mount regressions.

## Initial decision

**CHANGES_REQUIRED.** Open Critical: 0; Major: 8; Minor: 0.

The core single-Python-Kernel architecture, scientific baseline, COCOS/signs,
normalization, `2*pi`, canonical gfile, local exact result and recovery evidence
remain intact. No finding authorizes a science change or broader cookie/CORS/DNS
policy. M14 cannot perform live external writes or pass acceptance until all
eight findings are repaired and re-reviewed from a new immutable commit.
