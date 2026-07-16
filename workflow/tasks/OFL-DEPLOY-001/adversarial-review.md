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

### OFL-DEPLOY-001-F001 — Major — resolved

**The promotion topology treats process liveness as complete service
readiness.** Compose marks the API healthy using `/health/live`, and
`cloudflared` depends on that health. The container evidence then calls the same
Docker state `api_healthy`. A live process with a missing/incompatible worker,
unprepared preview, failed storage or database readiness can therefore satisfy
the local promotion gate.

Repair must make the production health check use `/health/ready`, retain a
separate liveness endpoint for restart diagnosis, and add a regression proving
not-ready worker/Kernel/storage cannot authorize connector start or evidence.

### OFL-DEPLOY-001-F002 — Major — resolved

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

### OFL-DEPLOY-001-F003 — Major — resolved

**Remote CORS validation checks the wrong endpoint.** The service intentionally
applies credentialed CORS only to protected `/v1/*`; `/health/ready` is public.
`remote_validation.py` nevertheless requires allow-origin and
allow-credentials on `/health/ready`, so a correct live service fails while the
actual protected-route preflight is never tested.

Repair must validate readiness semantics independently, issue a real OPTIONS
preflight to a protected endpoint with the exact Origin/method/headers, and
check its credentialed CORS response. Add success and mutation regressions.

### OFL-DEPLOY-001-F004 — Major — resolved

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

### OFL-DEPLOY-001-F005 — Major — resolved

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

### OFL-DEPLOY-001-F006 — Major — resolved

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

### OFL-DEPLOY-001-F007 — Major — resolved

**The remote static validator accepts cross-origin redirects for deep links and
assets.** A detached mutation returned the frozen bytes and accepted headers
from `attacker.invalid` as the final `/explorer` and JavaScript asset URLs; the
validator still returned success because only the root final URL was checked.

Repair must require every deep-link and asset final URL to equal the exact
requested Pages URL, and add the reproduced cross-origin redirect regression.

### OFL-DEPLOY-001-F008 — Major — resolved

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

## Repair-cycle findings

The first repair target exposed four additional blocking paths. They were
recorded instead of being folded silently into the original findings.

### OFL-DEPLOY-001-F009 — Major — resolved

**The remote Chromium gate disabled the deployed CSP.** `bypassCSP: true`
allowed the accepted browser journey to succeed even if the site's own scripts,
styles or requests would be blocked for a real user. The repair removes the
bypass and injects axe as Playwright init instrumentation. A regression rejects
any return of `bypassCSP`; the final local Chromium suite passes with normal CSP
behavior.

### OFL-DEPLOY-001-F010 — Major — resolved

**The Tunnel inverse used an undocumented delete query.** The current official
Cloudflare Tunnel delete API declares no `cascade` parameter. The inverse now
uses the documented bare DELETE endpoint, only after connector/DNS/domain
preconditions pass, and a request-shape regression forbids query parameters.

### OFL-DEPLOY-001-F011 — Major — resolved

**Pages promotion did not prove production identity.** A branch/commit match
with the wrong Cloudflare environment could be accepted, and API/domain
promotion did not prove that the recorded deployment was still canonical. The
repair binds `m14-preview` to `preview`, `main` to `production`, and requires the
exact deployment ID to be canonical before either promotion write. Wrong-
environment and noncanonical mutations now fail before DNS changes.

### OFL-DEPLOY-001-F012 — Major — resolved

**A concurrent Pages rollback during DNS/domain writes was not detected by the
transaction postcondition.** Both promotion paths now re-read and compare the
canonical deployment after their write. A race leaves the pre-write private
journal in recoverable `applying` state and blocks promotion; the reproduced API
race has a regression.

### OFL-DEPLOY-001-F013 — Major — resolved

**The release client assumed every API token was user-owned.** The replacement
credential is an account-owned API token, for which Cloudflare exposes
`/accounts/{account_id}/tokens/verify`; the legacy user endpoint returned 401
before any resource inventory. The repair verifies the account endpoint after
unique zone/account discovery, compares the configured account identity, and
falls back to user-token verification only for an explicit 401/403. Transport
failures remain fatal. Three focused regressions and a live active-token probe
pass without exposing the token or account ID.

### OFL-DEPLOY-001-F014 — Major — resolved

**The generic list client sent an invalid Pages page size and misclassified a
valid Pages token as unavailable.** Cloudflare returned HTTP 400, error 8000024,
because `per_page=100` is not accepted by this Pages endpoint; the same request
with the endpoint default 10 succeeds. The repair uses 10 only for the exact
account Pages path and keeps 100 for Zone/Tunnel lists. A regression asserts both
request shapes and the live Pages inventory now passes.

### OFL-DEPLOY-001-F015 — Major — resolved

**Tunnel configuration normalization rejected Cloudflare's disabled default and
left a recoverable partial bootstrap.** Cloudflare correctly stored the exact
two-rule ingress but injected `warp-routing.enabled=false` in the read-back. The
normalizer now accepts only that semantically inert value; `true`, unknown keys,
paths or other ingress changes still fail. The first task-created Pages/Tunnel
pair was removed by `rollback-bootstrap`, all six DNS records were unchanged,
and a clean bootstrap replay succeeded with a healthy connector.

### OFL-DEPLOY-001-F016 — Major — resolved

**The documented remote-browser file-path entrypoint could not import the
repository package.** It failed before Chromium with `ModuleNotFoundError`.
README and the runbook now use `python -m scripts.run_remote_browser_qualification`.
The module entrypoint passed both the immutable preview and restored-main
Pages browser gates.

### OFL-DEPLOY-001-F017 — Major — resolved

**The operator sample named the wrong zone variable and local exact smoke lacked
the remote runner's automation-safe dotenv input.** A copied sample could not
pass inventory, while a noninteractive release runner had no approved way to
transport the protected password. The sample now names `CLOUDFLARE_ZONE`; smoke
adds strict `--env` loading, keeps terminal prompting as fallback, never places
the password in argv/evidence, and fails with a redacted message. Focused
credential and browser-runner tests pass.

## Final detached re-review

- Final repair target:
  `4f8b46dee8ff601f4651cf817263576511d7b64b` (including focused F013-F017
  live-preflight repairs after `cb1d10c`).
- Detached worktree: `/tmp/openfusionlab-m14-final-review-cb1d10c`.
- Full deployment/container/provenance replay at `cb1d10c`: **104 passed**.
- Focused F013/F014 detached replay: **99 deployment tests passed**.
- Focused F015-F017 detached replay plus latest integration gate: **109 passed**.
- Focused F001-F012 mutation replay: **16 passed**, 79 deselected.
- Frontend unit replay: **65 passed**; remote TypeScript configuration compiled
  and enumerated four preview/production/outage browser gates.
- Builder-side final-source Chromium journey: **41 passed**.
- Production bundle budget stayed at 251,570 raw / 78,969 gzip eager bytes.
- Active-token scan: 571 tracked files, zero matches.

The reviewer also checked the current official Cloudflare Pages rollback and
Tunnel configuration/token/delete references. The documented Pages rollback
and remote Tunnel endpoints match the repaired requests; the unsupported
Tunnel delete query was removed.

## Live-apply adversarial findings

The live sequence deliberately kept the repair loop active after the detached
review. Five further Major findings were reproduced against real Docker,
Cloudflare Pages/DNS/Tunnel and Chromium behavior and fixed before acceptance.

### OFL-DEPLOY-001-F018 — Major — resolved

**Docker 29 reports `network_mode: none` as a real `none` network attachment.**
The evidence collector treated any `NetworkSettings.Networks` entry as network
access and rejected the correctly isolated worker. The repair accepts only an
absent mapping or exactly the single `none` key and rejects every additional
network. Real Docker evidence and detached mutations pass.

### OFL-DEPLOY-001-F019 — Major — resolved

**Pages domain activation was awaited before creating the apex CNAME required
for that activation.** Cloudflare returned `CNAME record not set`, producing a
transactional deadlock. The repaired transaction journals the domain, creates
the exact proxied apex CNAME, then polls activation and rechecks canonical Pages
identity and unrelated DNS. Two real partial associations were rolled back with
all mail/TXT records intact before the final association succeeded.

### OFL-DEPLOY-001-F020 — Major — resolved

**The campus primary resolver retained a long negative cache after Cloudflare
DNS became correct.** The backup campus resolver and `1.1.1.1` returned the
records while the primary returned a negative SOA response. No system resolver
was changed. The repair permits only an unauthenticated loopback HTTP proxy for
the Chromium qualification process and records the resolution mode without the
proxy URL; the independent Python validator used a disposable non-root,
read-only, capability-free container with container-only DNS. Final host-system
DNS validation subsequently passed.

### OFL-DEPLOY-001-F021 — Major — resolved

**Cloudflare automatic Web Analytics injected a foreign browser request.** The
live CSP/foreign-origin gate detected `static.cloudflareinsights.com`; accepting
that request would silently change the reviewed browser surface. Root HTML now
sends `Cache-Control: public, no-transform`, which Cloudflare documents as the
opt-out for automatic transformation. Edge request analytics remains available;
preview, production, rollback and final bundle hashes all pass without a
foreign browser origin.

### OFL-DEPLOY-001-F022 — Major — resolved

**The production browser gate rejected an accepted exact result solely because
it displayed the published warning-qualified heading.** The captured state was
otherwise exact and export-eligible: `qualified_local_v1`, PDE residual
`9.314e-10`, verified manifest/files and enabled ZIP. The assertion now accepts
only the two exact approved headings—clean convergence or convergence with the
published warning—while retaining all truth, export, ZIP, axe and responsive
assertions. The final live production run passes in 86.48 s.

### OFL-DEPLOY-001-F023 — Minor — resolved

**One workflow test still asserted the retired `CLOUDFLARE_ZONE_ID` sample key.**
The strict loader, release tests and repaired `.env.example` consistently use
`CLOUDFLARE_ZONE`; only the final program-plan test was stale. Commit `4d75dbf`
aligns that assertion, and the focused workflow/release replay passes 57 tests.

## Live rollback attack and final re-review

- Pages production rollback restored the prior accepted deployment, followed by
  a final deployment of the same 37-file bundle.
- Connector-stop outage and task-owned API-DNS deletion each left the static
  site truthful with 2 Chromium passes and 2 mode-scoped skips.
- The complete destructive inverse was rehearsed in the required order. DNS
  counts changed 8 → 7 → 6 → 7 → 8; exact projections proved every unrelated
  MX/TXT/other record unchanged.
- API and apex were recreated from fresh journals, CORS was reduced to the exact
  apex, and final container evidence passed 24/24 checks.
- Final remote validation verified 34 served assets, TLS, headers, protected
  CORS and Kernel 1.0.0. The public exact protocol journey verified 8/8
  artifacts in 83.71 s; final Chromium passed in 86.48 s.
- The bundle is `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3`;
  all 3,618 original checksums and the canonical gfile remain unchanged.

## Final repair decision

**M14_PASS_WITH_LIMITATIONS.** Open Critical: 0; Major: 0; Minor: 0. All 23
findings are resolved. The only accepted operational limitations are token
rotation/least-privilege narrowing and the single-campus-host availability and
backup domain, both carried into M15. The Kernel, scientific output, COCOS,
signs, normalization and `2*pi` remain unchanged. M15 has not started.
