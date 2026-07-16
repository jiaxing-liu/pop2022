# OFL-DEPLOY-001 — fix and re-review report

## Fix lineage

- Reviewed implementation: `4d7a75179b47c7252a39c32f8f0587e068337ec4`.
- Main repair: `8efac5e94196f0abcd538ec3455c60b8e0e55f4a`.
- Crash-recovery repair: `4d7342e3296dc3721200cefa072449d45a324a42`.
- Pages/CSP/API-shape repair: `ec3f759fbbf0807d5bd1c6dc727555908ad39cc5`.
- Final canonical-race repair:
  `cb1d10cea585c30121afe61fc74811c1645fdfbd`.
- Account-owned token verification repair:
  `a8d0b634da8c7f0e4dc817cf0e3ebfc17a3eeb17`.
- Pages pagination repair:
  `e9bb7723f80a025011e355c7ceff63f1c4905ca2`.
- Tunnel default-response repair:
  `9935139cbf30e9ce2d375afea3526e969f0acfc4`.
- Portable remote-browser invocation repair:
  `cb160da2d5118faa84d9fec20545840bbfa15aa0`.
- Secret-safe local-smoke credential repair:
  `4f8b46dee8ff601f4651cf817263576511d7b64b`.
- Live preflight documentation repair: `8f25001`.
- Docker 29 isolation evidence repair: `1015e37`.
- Pages apex activation ordering repair: `2a59f3e`.
- Process-scoped qualification network repair: `33610d3`.
- Cloudflare transformation opt-out repair: `1126b4b`.
- Warning-qualified exact-browser repair: `323ebcc`.
- Final dotenv-contract test repair: `4d75dbf`.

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
| F013 | account-owned tokens use Cloudflare's account token verification endpoint; user-token fallback is restricted to 401/403 and the configured account must own the discovered zone | account-token, user-token fallback and transport-failure regressions plus live account-token verification | resolved |
| F014 | Cloudflare Pages list calls use the API's accepted page size 10 while Zone/Tunnel calls retain 100 | endpoint-specific pagination regression plus live Pages list response | resolved |
| F015 | Tunnel semantic normalization accepts only Cloudflare's injected `warp-routing.enabled=false` default in addition to the exact ingress; enabled routing or any unknown field still fails | false/true/default and ingress-mutation regression; partial bootstrap rollback and clean replay | resolved |
| F016 | README/runbook invoke the remote browser through the import-safe module entrypoint | direct-path failure reproduction, module `--help`, preview and main Chromium live runs | resolved |
| F017 | `.env.example` names the actual `CLOUDFLARE_ZONE` key and local exact smoke can load protected credentials through the same strict dotenv boundary as the remote browser | 26 credential/runner tests; missing/duplicate/interpolation and no-secret evidence behavior | resolved |
| F018 | accept only Docker's absent or exact `none` network projection for the isolated worker | real Docker 29 topology plus extra-network mutation | resolved |
| F019 | journal domain, create the exact proxied apex CNAME, then await Pages activation and recheck canonical/unrelated state | two live partial rollback exercises plus association regressions | resolved |
| F020 | add a strict process-scoped loopback-proxy option and disposable container-only DNS qualification without changing system DNS | stale-primary/healthy-independent-resolver reproduction and final system-DNS pass | resolved |
| F021 | add `Cache-Control: public, no-transform` to root HTML and require it remotely | live Cloudflare analytics-injection reproduction; preview/main/rollback/final foreign-origin gates | resolved |
| F022 | accept only the two published exact-success headings while retaining export/manifest/ZIP/axe/reflow assertions | captured qualified-warning state plus final 86.48 s production Chromium run | resolved |
| F023 | replace the stale `CLOUDFLARE_ZONE_ID` workflow assertion with the strict `CLOUDFLARE_ZONE` contract | 57 focused workflow/release tests | resolved |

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
| `python -m pytest tests/deployment tests/service/test_container_contract.py tests/geqdsk/test_output_provenance.py -q` | passed | 113 passed on the final source tree |
| focused F001-F012 adversarial selection | passed | 16 passed, 79 deselected |
| `npm run test:unit` | passed | 65 passed in detached final worktree |
| remote TypeScript compile and Playwright `--list` | passed | four preview/production/outage tests enumerated |
| `npm run test:e2e` | passed | 41 Chromium tests on the final source tree |
| `npm run build` | passed | 251,570 raw / 78,969 gzip eager bytes |
| active Cloudflare-token/password scan | passed | 572 tracked files, zero matches |
| `python -m pytest -q` before F023 | qualified failure | 566 passed, one inherited FreeGS skip and one stale dotenv-key assertion in 620.17 s; F023 repaired and focused replay passed |
| `python -m pytest tests/deployment -q` after F013/F014 | passed | 99 passed; focused fixes also re-reviewed from detached worktrees |
| latest deployment/container/GEQDSK provenance gate | passed | 109 passed after F015-F017 |
| original POP checksums | passed | all 3,618 frozen entries |
| live preview/final remote validation | passed | 34 served assets, TLS/headers/CORS and Kernel 1.0.0; bundle `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3` |
| live production protocol/browser | passed | exact 8/8 artifacts in 83.71 s; Chromium 2 passed/2 mode-skipped in 86.48 s |
| full Pages/domain/API rollback and restore | passed | DNS 8 → 7 → 6 → 7 → 8 with unrelated records unchanged; final container topology 24/24 |

## Official interface cross-check

The repair was compared with Cloudflare's current primary documentation for:

- Pages production rollback:
  <https://developers.cloudflare.com/api/resources/pages/subresources/projects/subresources/deployments/methods/rollback>;
- remote Tunnel configuration and token:
  <https://developers.cloudflare.com/api/resources/zero_trust/subresources/tunnels/>;
- Tunnel deletion:
  <https://developers.cloudflare.com/api/node/resources/zero_trust/subresources/tunnels/subresources/cloudflared/methods/delete/>.
- account-owned token verification:
  <https://developers.cloudflare.com/api/resources/accounts/subresources/tokens/methods/verify/>;
- Pages project listing and accepted permission model:
  <https://developers.cloudflare.com/api/resources/pages/subresources/projects/methods/list/>.

The endpoints and Pages rollback semantics match. The undocumented delete query
found during review was removed.

## Final external gate

The account-owned token passed Zone, DNS, Pages, Tunnel and Tunnel-configuration
probes. The task created one Pages project and one remotely managed Tunnel,
deployed preview/main, promoted only the exact API/apex CNAMEs, and preserved all
six pre-existing DNS records. Preview, public API, same-site production,
connector outage, Pages rollback and the full domain/API inverse-and-restore
sequence passed. Final inventory contains one Pages project, a healthy task
Tunnel and eight DNS records.

## Re-review verdict

**M14_PASS_WITH_LIMITATIONS.** The repaired code and live deployment have zero
open Critical/Major/Minor findings. Rotate the conversation-exposed API token to
a narrower non-runtime token and add a physically separate backup/capacity gate
in M15. Do not begin M15 inside this task.
