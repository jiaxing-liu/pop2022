# OFL-DEPLOY-001 — fix and re-review report

## Fix lineage

- Reviewed implementation: `4d7a75179b47c7252a39c32f8f0587e068337ec4`.
- Main repair: `8efac5e94196f0abcd538ec3455c60b8e0e55f4a`.
- Crash-recovery repair: `4d7342e3296dc3721200cefa072449d45a324a42`.
- Pages/CSP/API-shape repair: `ec3f759fbbf0807d5bd1c6dc727555908ad39cc5`.
- Final canonical-race repair:
  `cb1d10cea585c30121afe61fc74811c1645fdfbd`.

## Finding disposition

| Finding | Repair | Regression/re-review | State |
|---|---|---|---|
| F001 | Compose and current-container evidence require complete `/health/ready`; `/health/live` remains diagnostic only | liveness-only health mutation fails | resolved |
| F002 | `SameSite=Strict` remains frozen; pre-apex is static/readiness/preflight/Python protocol only, final auth runs same-site at the apex | staged-origin and mode-scoped browser checks | resolved |
| F003 | readiness is checked without CORS assumptions; a real OPTIONS request validates protected `/v1/capabilities` CORS | success plus method/header/origin/preflight mutations | resolved |
| F004 | every Pages/domain/DNS/Tunnel write and inverse has an atomic private `applying` journal; bootstrap/domain inverses and crash replay exist | journal-at-first-write, partial-write recovery, replay and drift tests | resolved |
| F005 | release plan and every transaction enforce exact Pages/Tunnel/API/apex ownership before writes and exact DNS postconditions | local Tunnel, unrelated CNAME, apex and drift attacks | resolved |
| F006 | secret-safe remote Chromium runner implements preview, production and outage modes with atomic evidence | origin/mode, credentials, exact/download, axe/reflow and stale-success gates | resolved |
| F007 | root, deep link and every frozen asset require the exact requested final URL | cross-origin redirect mutations fail | resolved |
| F008 | API, worker and connector mounts are exact allow-lists; Docker socket/extras and unsafe secret metadata fail | mount and secret-metadata attacks | resolved |
| F009 | removed `bypassCSP`; axe is an init script while application resources remain under deployed CSP | source guard, TypeScript compile and Chromium replay | resolved |
| F010 | removed undocumented Tunnel-delete `cascade` query and retained the documented bare DELETE | request-shape assertion plus official API comparison | resolved |
| F011 | Pages branch is bound to Cloudflare environment; API/domain promotion requires the exact canonical production ID | wrong-environment and noncanonical pre-write mutations | resolved |
| F012 | API/domain transactions recheck canonical production after their writes and retain a recoverable journal on race | post-write canonical-race mutation | resolved |

## Crash and inverse audit

- A crash before a Cloudflare write leaves an `applying` journal and no inferred
  success.
- A crash after Pages/API/domain/Tunnel mutation can recover ownership from the
  pre-write branch/commit/target/before snapshot without adopting unrelated
  state.
- Preview deletion, API CNAME deletion, Pages domain/CNAME removal and Tunnel
  ingress restore are idempotent when the exact prior result is already live.
- Any ambiguous identity, unrelated DNS drift, wrong canonical deployment,
  active Tunnel or unexpected ingress blocks the inverse.
- Full teardown order is domain, API, Pages deployments, stopped connector,
  bootstrap. Local SQLite, artifacts and backups are never deleted.

## Final tests

| Command | Result | Evidence |
|---|---|---|
| `python -m pytest tests/deployment tests/service/test_container_contract.py tests/geqdsk/test_output_provenance.py -q` | passed | 104 passed in detached `cb1d10c` worktree |
| focused F001-F012 adversarial selection | passed | 16 passed, 79 deselected |
| `npm run test:unit` | passed | 65 passed in detached final worktree |
| remote TypeScript compile and Playwright `--list` | passed | four preview/production/outage tests enumerated |
| `npm run test:e2e` | passed | 41 Chromium tests on the final source tree |
| `npm run build` | passed | 251,570 raw / 78,969 gzip eager bytes |
| active Cloudflare-token scan | passed | 571 tracked files, zero matches |
| `python -m pytest -q` | passed | 558 passed, one documented FreeGS environment skip in 614.76 s |

## Official interface cross-check

The repair was compared with Cloudflare's current primary documentation for:

- Pages production rollback:
  <https://developers.cloudflare.com/api/resources/pages/subresources/projects/subresources/deployments/methods/rollback>;
- remote Tunnel configuration and token:
  <https://developers.cloudflare.com/api/resources/zero_trust/subresources/tunnels/>;
- Tunnel deletion:
  <https://developers.cloudflare.com/api/node/resources/zero_trust/subresources/tunnels/subresources/cloudflared/methods/delete/>.

The endpoints and Pages rollback semantics match. The undocumented delete query
found during review was removed.

## Remaining external gate

All local Critical/Major findings are resolved. M14 is not yet accepted because
the supplied Cloudflare token last returned HTTP 403 for Pages and Tunnel reads.
No external resource has been mutated. Live bootstrap, preview, production,
remote same-site exact/download, connector outage and full rollback rehearsal
must pass after an account-scoped Pages Write and Tunnel Write token is
available.

## Re-review verdict

**FIX_GATE_PASS; M14_ACCEPTANCE_BLOCKED_EXTERNAL.** The repaired code has zero
open Critical/Major finding. Do not merge/tag M14 and do not begin M15 until the
live Cloudflare sequence and acceptance evidence pass.
