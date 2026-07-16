# Current handoff

## Current milestone

M14 `OFL-DEPLOY-001` has completed its local implementation, detached
adversarial review and F001-F012 repair cycle with zero open Critical/Major
finding. External mutation is still blocked before the first write because the
current token cannot read Pages or Tunnel APIs. M14 is not accepted; M15 has not
started. The product still has one server-side Python scientific Kernel and no
browser scientific solver.

## Branch and refs

- Active branch: `codex/cloudflare-deployment-m14`.
- Accepted base/tag: `b5e645e`, `browser-qualification-v1-accepted`.
- M14 spec: `176a189`.
- M14 implementation/review: `4d7a751`, `d5731dd`.
- M14 repair lineage: `8efac5e`, `4d7342e`, `ec3f759`, final code repair
  `cb1d10cea585c30121afe61fc74811c1645fdfbd`.
- Cloudflare writes performed: none.

## Completed locally

- Pinned application and cloudflared images; API/worker read-only and non-root;
  production API has no host port and worker has no network.
- Real protected login/CSRF/preview/exact-GEQDSK/download smoke: 76.90 s, eight
  artifacts, all sizes/hashes/manifest fields verified.
- Online 37-file backup and fresh-root restore; a new 78.96-second exact smoke
  independently verified all eight restored artifacts.
- Frozen 37-file Pages bundle, secret-safe inventory/plan/bootstrap/deploy/
  domain/API/rollback commands, independent remote byte/header/TLS validator.
- Static-only branch preview, noindex main/API pre-apex journey and final apex
  ordering without a temporary DNS hostname.
- Fresh self-digesting smoke and current-container promotion evidence: image/
  build identity, CORS, health, no port, network isolation and connector mount.
- Exact apex/API DNS ownership checks preserve unrelated and same-name MX/TXT
  records; mutation and rollback fail closed on drift.
- Complete `/health/ready`, protected OPTIONS preflight, exact mount allow-list,
  transaction journals/crash replay and documented inverse ordering.
- Secret-safe remote Chromium preview/production/outage runner with deployed CSP
  enforcement, final same-site auth/exact/download and stale-success rejection.
- Exact Pages environment and canonical deployment checks both before and after
  API/domain writes.

## Tests and evidence

```text
deployment + container + GEQDSK provenance: 104 passed
focused F001-F012 mutations: 16 passed, 79 deselected
web unit: 65 passed
local Chromium: 41 passed
workflow fix gate: PASS; 13 workflow tests passed
complete Python: 558 passed, 1 documented FreeGS environment skip in 614.76 s
local exact smoke: PASS, 76.90 s, 8/8 artifacts
backup/restore exact smoke: PASS, 78.96 s, 8/8 artifacts
web eager JS: 251,570 B raw / 78,969 B gzip
asset bundle: 77fb6020f65145c05b09f2ab0e654f5e8f91d290c3c549b92ffb05a0a347a9e3
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

## External blocker

- Current token probes: token verify, Zone read and DNS read pass; Pages read
  and Tunnel read return HTTP 403.
- Required replacement scope: account Pages Edit, account Tunnel Edit (possibly
  labelled Cloudflare One Connector/cloudflared Write), zone DNS Edit and zone
  Read, restricted to `openfusionlab.com`.
- Latest read-only recheck: 2026-07-16 10:43:02 UTC; six DNS records observed;
  no writes.
- Redacted snapshot:
  `3f082d38a653310c43e0f0699b78d418d502f9542d7d345a43dc8ddf41595442`.
- Blocked plan:
  `0cc2340748c4cfae628ba5589bb26c9ec4a100a31f3b07d9e4cdf25574e08e18`;
  missing probes are exactly `pages_read` and `tunnel_read`.
- A blocked bootstrap was falsified: it created no journal, Tunnel token or
  external write. Existing mail/TXT/`cloud.openfusionlab.com` DNS is unchanged.

## Remaining M14 work

1. supply/reissue the scoped token and regenerate a ready inventory/plan;
2. bootstrap Direct Upload Pages and exact remote-managed Tunnel;
3. run static-only branch preview, upload main, configure exact temporary CORS,
   rerun fresh local exact smoke, capture fresh no-port container evidence;
4. promote API, run full pages.dev/API journey, then associate apex and reduce
   CORS to the final origin;
5. run final HTTPS/auth/exact/download/outage checks and Pages plus DNS/Tunnel
   rollback/restore rehearsal;
6. record live evidence, pass M14 acceptance, tag/merge, then stop.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, current-domain certificate and failure semantics.
- Single independently callable Python scientific Kernel.
- Secret values: never print, commit, log, pass as command literals or embed in
  static/browser artifacts.

## Next recommended action

Supply/reissue a token with the four exact scopes, then execute the already
frozen live runbook. Local adversarial review and repair are complete. Live
promotion remains fail-closed until both Pages and Tunnel probes pass; do not
start M15 or any new product feature.

---

# Previous M13 handoff

## Current milestone

M13 `OFL-QA-001` is accepted after detached adversarial repair. Live Python
Kernel-to-browser parity, service/GEQDSK boundaries, Chromium/Firefox/WebKit,
accessibility, visual and performance budgets are frozen. M14 Cloudflare/static
site plus outbound Tunnel deployment is active next. There is one Python
scientific Kernel and no browser scientific implementation.

## Branch and refs

- Development branch: `codex/browser-qualification-m13`.
- Accepted predecessor: `local-data-v1-accepted` at `9d8f3b9`.
- M13 spec/amendment: `504f7c7`, `b377b94`.
- Initial implementation/report: `92df782`, `a39b5db`.
- Initial review: `e64a5eb`.
- Repair: `4d130c0`.
- Re-review record: `55a0e65`.
- Intended tag: `browser-qualification-v1-accepted`.

## Completed

- Regenerate eight live Kernel responses and real artifact bundles; compare 858
  semantic leaves and ten asymmetric rectangular-grid samples.
- Strictly bind response artifacts to the signed manifest and verify every byte.
- Split public/bootstrap, Explorer, validator, data and packaging modules; eager
  JavaScript is 251,570 B raw / 78,969 B gzip.
- Qualify actual login, preview, exact, stale, failure, cancel, verified data,
  import/history and exact-GEQDSK in Chromium, Firefox and WebKit.
- Run full A/AA axe states, keyboard, touch, reduced motion, 640x512 reflow and
  manually inspect six project-specific cross-engine images.
- Freeze cold-context page, preview, exact, cancel, ZIP/import/history and heap
  budgets with machine-readable PASS/FAIL evidence.
- Pin WebKit to the official Playwright 1.61.1 image digest and use a read-only
  repository mount.
- Keep COCOS 3, signs, normalization, `2*pi`, current domain, source files,
  accepted outputs and canonical gfile unchanged.

## Tests

```text
python scripts/run_browser_qualification.py: PASS, 12/12 gates
live parity: 8 responses / 858 leaves
web unit: 65 passed
strict Chromium: 41 passed
Chromium + Firefox qualification: 15 passed
digest-pinned WebKit: 7 passed
service / external GEQDSK: 62 / 13 passed
complete Python: 456 passed, 1 inherited FreeGS environment skip in 618.51 s
original checksums: all 3,618 passed
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

Final cold-context/runtime values: DCL p95 47.5 ms; FCP p95 152 ms; preview
dispatch p95 200.82 ms; response-visible p95 16.02 ms; exact admission 81.46 ms;
cancel terminal 353.51 ms; heap growth 2.74 MiB.

## Adversarial findings

- F001 resolved: response and signed manifest descriptor sets are identical.
- F002 resolved: actual login and all named full A/AA states run in every engine.
- F003 resolved: each Home timing sample uses a fresh browser context.
- F004 resolved: WebKit command uses exact tag plus SHA-256 digest.
- F005 resolved: a failed one-command gate atomically writes the failed step.
- Open Critical/Major/Minor: 0/0/0.

## Known limitations

- One qualified interactive case and bounded M6 current domain; no unrestricted
  free-boundary claim.
- Exact-X GEQDSK Q remains the documented last-interior hold.
- Imported hashes are integrity evidence, not server authorization.
- Automated axe is not complete WCAG certification.
- Campus desktop plus one exact worker remains one availability domain.
- Raw POP directories/PDF are immutable untracked inputs and must never be
  staged, edited, moved or deleted.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, domain certificate and failure semantics.
- Single independently callable Python scientific Kernel.
- Secret values: never print, commit, log or embed them in browser assets.

## Next recommended milestone

M14 must first inventory current Cloudflare/account/DNS/Pages/Tunnel state using
redacted `.env` parsing, freeze rollback and least-privilege scope, then deploy
immutable static/API previews. Promote only after HTTPS, headers, auth, outage,
exact-job, backup/restore and rollback evidence passes. M15 performs a separate
production adversarial release review.
