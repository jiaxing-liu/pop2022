# Current handoff

## Current milestone

M11 `OFL-WEB-001` is acceptance-tested. The production static public site and
authenticated API-driven Equilibrium Explorer are frozen after detached
adversarial repair. M12 local import/export/history is active next. There is one
Python scientific Kernel; no browser scientific implementation exists.

## Branch and refs

- Current development branch: `codex/site-explorer-m11` (to be fast-forwarded
  into `main` after this handoff commit).
- Accepted predecessor: `product-design-v1-accepted`
  (`24863d581f999ecf524f5509be9c061609cca270`).
- M11 specification: `e249b2c06a68ef110d2838fdf47000d38e0fe3fe`.
- Initial reviewed implementation: `418b3e131bf1dc9aeed74fd34861b67dd5527d11`.
- Adversarial review evidence: `0b78b54`.
- Repair: `e620b8d95a432e9d9f7c1a5d5fe2bcd75fd33d28`.
- Acceptance-tested ref: `70088e5d9857ac1b37ccd317418ec7417a68178a`.
- Intended acceptance tag after final evidence: `site-explorer-v1-accepted`.

## Completed

- Added static Home, Model, Guide, Formats, Login and protected Explorer routes
  with strict production CSP and only local assets/fonts.
- Added one-use login challenge, credentialed exact-origin API calls,
  CSRF-in-memory, session restore/logout/expiry and no credential persistence.
- Generated TypeScript transport types and standalone Ajv validation from the
  Python-owned Kernel contract; accepted capability data is build-frozen.
- Recomputed the service's current-domain certificate and fail closed on any
  certificate/anchor/group/baseline/scale/radius/definition drift.
- Added seven signed current controls with Python-equivalent membership
  roundoff, coupled-domain validation and no clipping.
- Added non-equilibrium preview plus exact submit/poll/cancel and explicit
  queue/running/cancelled/timeout/interrupted/failure/warning/success/stale
  states.
- Bound preview response provenance/groups/deltas/currents to its request and
  exact job/state/certificate/anchor/groups/currents/result SHA to the retained
  exact request before render.
- Rendered returned non-square R-Z arrays, Kernel boundary/LCFS, axis and X
  points; D3 contours are isolated display-only lines.
- Preserved structured service error code plus message. Preview uses
  `request_sha256`; exact uses the state ID; random request ID remains only a
  transport correlation value.
- Added 23 deterministic images, including home/preview/exact/stale/failure at
  desktop, tablet, mobile and reflow, with manual inspection and reduced-motion,
  no-overflow, keyboard/touch and axe evidence.
- Kept COCOS 3, signs, normalization, `2*pi`, qualified domain, original
  sources, accepted scientific outputs and canonical gfile unchanged.

## Tests

```text
Web unit and production build
24 passed; TypeScript/Vite/strict-CSP/generated-contract checks passed

Chromium product suite
33 passed in 53.7 s; 0 skipped; all 23 deterministic images matched

Detached repair re-review at e620b8d
fresh npm ci; 26 attack-augmented web tests; 8 focused service attacks;
33 browser tests in 53.6 s; 120 Python tests in 95.94 s; tree clean

Complete repository
445 passed, 1 skipped in 622.60 s

Original source checksums
PASS

Canonical gfile
878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5

Architecture
one Python Kernel true; browser scientific rewrite false; exact concurrency 1
```

The one skip is the inherited FreeGS 0.8.2 critical-point environment bound to
Python 3.12/NumPy 1.26.

## Adversarial findings

- F001 resolved: service and browser now verify the full accepted capability
  identity, including stale-content and well-formed-forgery attacks.
- F002 resolved: preview and exact responses are bound to the submitted
  scientific request and result identity before display.
- F003 resolved: the required cross-viewport truth/failure image matrix and
  reduced-motion evidence exist and were manually inspected.
- F004 resolved: preview hash, correlation request ID and exact state ID have
  distinct semantics and labels.
- F005 resolved: stable structured error codes survive adapter, reducer and UI.
- Open Critical: 0. Open Major: 0. Open Minor: 0.

## Known limitations and release blockers

- M11 does not download, import, package or persist scientific results. M12 owns
  those data-integrity surfaces.
- Kernel v1 qualifies one interactive case. Other paper cases remain validation
  evidence, not selectable product claims.
- Real API/Kernel browser parity, Firefox/WebKit and performance qualification
  remain M13 gates.
- The exact-X GEQDSK Q endpoint remains the documented last-interior hold.
- The campus desktop remains one availability domain. M14/M15 require backup,
  restore/migration, secret rotation and host-loss evidence before release.
- Cloudflare Pages/Tunnel/DNS and production credentials remain untouched.
- Raw POP directories/PDF are expected untracked immutable workspace inputs and
  must never be staged, moved, edited or deleted.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, supported current-domain certificate or failure semantics.
- The single independently callable Python scientific Kernel without a reviewed
  ADR and new scientific qualification.
- M11 capability, request/result identity, preview-versus-equilibrium, stale
  evidence, error-code and responsive truth contracts.
- Secret values: never print, commit, log, embed in browser assets or downloaded
  cases. Read `.env` only in the explicit M14 deployment task, with redaction.

## Next recommended milestone

Start M12 from the accepted M11 tag on a dedicated branch:

1. specify artifact selection, manifest/hash binding, download authorization,
   import schemas, ZIP behavior, IndexedDB versioning/migration/quota/clear and
   privacy boundaries before implementation;
2. download only server/Kernel-generated immutable scientific artifacts and
   verify descriptor size/hash/result identity before exposing them;
3. import supported request/case/result records through strict versioned
   validation without treating imported results as fresh compute;
4. persist only non-secret recent case/job/result references in IndexedDB with
   migration and explicit clear/delete controls;
5. run detached data-integrity/privacy/adversarial review before M13 parity and
   cross-browser qualification.

M12 does not alter scientific algorithms or deploy Cloudflare. M13 qualifies
the complete browser transport and visuals; M14/M15 deploy and independently
accept the release.
