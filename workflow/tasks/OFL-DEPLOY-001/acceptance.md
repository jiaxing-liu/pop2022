# OFL-DEPLOY-001 — M14 acceptance

## Decision

**PASS_WITH_LIMITATIONS** on 2026-07-17 (Asia/Shanghai).

M14 is accepted as the deployed beta candidate. The accepted static client is
live at `https://openfusionlab.com`; the authenticated API is reachable only
through the outbound Cloudflare Tunnel at `https://api.openfusionlab.com`.
Production Compose exposes no host port, the worker has no network, and the
browser still contains no scientific solver. M15 independent release
qualification has not started.

Accepted code/ref: `4d75dbf57f189d5c1e49856a84e15c2ef218b7e0`.

## Final live state

| Item | Accepted observation |
|---|---|
| Pages project | one `openfusionlab` project; production branch `main` |
| Canonical deployment | `924c0ad0-2bbc-4110-ae3d-ca5a5078d96a` |
| Production bundle | 37 files; `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3` |
| Tunnel | one task-owned `openfusionlab-api` Tunnel; remotely managed; `healthy` |
| DNS | 8 records total; proxied apex and API CNAMEs plus all original MX/TXT records |
| Final inventory | all six read probes pass; redacted snapshot `04281a25b420221fb795b49320708bb72fd468e8f7c434ec31b3d914b4e42ab7` |
| Containers | 24/24 topology/security checks; API CORS exactly `https://openfusionlab.com` |
| Origin exposure | no production host port; Tunnel ingress is API hostname then 404 fallback |

## Live qualification

| Gate | Result |
|---|---|
| immutable preview | 34 served assets verified; Chromium 2 passed / 2 mode-skipped |
| production HTTPS/assets/headers/CORS | passed at apex/API; Kernel `1.0.0`; bundle hash exact |
| production protocol journey | login, CSRF, preview, exact GEQDSK and 8/8 artifact bytes passed in 83.71 s |
| production Chromium | real same-site login, exact result, manifest/files/ZIP, axe and responsive checks; 2 passed / 2 mode-skipped in 86.48 s |
| connector outage | static site remained usable and exposed no stale success; 2 passed / 2 mode-skipped |
| API-DNS rollback outage | immutable Pages site remained truthful; 2 passed / 2 mode-skipped |
| source integrity | all 3,618 frozen checksums pass |
| canonical gfile | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` unchanged |
| secret scan | 572 tracked files; active API token/password values: zero matches |
| focused Python | 113 deployment/container/GEQDSK provenance tests passed |
| web | 65 unit tests and 41 local Chromium E2E tests passed; build budget passed |

The complete Python run before the final one-line dotenv-test repair reported
566 passed, one documented FreeGS environment skip and one stale test assertion
in 620.17 s. The stale assertion expected `CLOUDFLARE_ZONE_ID` although the
strict release interface uses `CLOUDFLARE_ZONE`; commit `4d75dbf` repairs it and
57 focused workflow/release tests pass. A final complete run is required before
the acceptance tag is created and its result is recorded in the manifest and
handoff.

## Rollback and restoration

- A second production Pages deployment was rolled back to the accepted first
  deployment and the accepted bundle was redeployed and revalidated.
- Two interrupted/partial domain-association paths were recovered from their
  pre-write journals during repair validation.
- The final full inverse was exercised in the required order: remove the Pages
  custom domain/apex CNAME, remove the task-owned API CNAME, validate truthful
  static outage, recreate the API CNAME, recreate the custom domain/apex CNAME,
  restore apex-only CORS, and rerun final live qualification.
- DNS counts moved from 8 to 7 to 6 and back to 8. Every transaction asserted
  that unrelated MX/TXT and other DNS records were unchanged.
- Connector-stop outage was also exercised and the connector was restored.
- Local SQLite, artifact and backup roots were not deleted or rewritten by any
  Cloudflare inverse.

## Adversarial disposition

All Critical/Major findings F001–F022 are resolved. F023 is a resolved minor
test-contract drift found by the final complete suite. No finding changed the
scientific Kernel, COCOS 3, flux/current signs, normalization, `2*pi`, QPSI,
accepted current domain, canonical output or original sources.

## Accepted limitations

1. The Cloudflare API token was disclosed in the operator conversation and has
   broader account permissions than the minimum release path needs. It is not a
   runtime dependency; rotate/revoke it and issue a zone/account-scoped token
   before M15.
2. The campus desktop, its local data disk and the single exact worker remain
   one availability/capacity domain. A physically separate encrypted backup and
   public-capacity/abuse qualification remain explicit M15 release conditions.
3. The existing scientific limitations remain unchanged, including the bounded
   M6 current domain and last-interior Q hold at the exact X-point.

## Scope confirmation

No reverse-LCFS feature, unrestricted free-boundary solver, browser scientific
Kernel, TypeScript/WASM solver, extra backend, user system or unrelated
Cloudflare resource was added. Stop after M14 acceptance and hand off M15 as the
next independent review milestone.
