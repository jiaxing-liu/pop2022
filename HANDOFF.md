# Current handoff

## Current milestone

M12 `OFL-DATA-001` is acceptance-tested after detached adversarial repair.
Verified downloads, exact-GEQDSK export, strict case import/export and bounded
browser-local history are frozen. M13 browser parity, cross-browser,
accessibility, visual and performance qualification is active next. There is
one Python scientific Kernel; no browser scientific implementation exists.

## Branch and refs

- Current development branch: `codex/local-data-m12` (to be fast-forwarded
  into `main` after this handoff commit).
- Accepted predecessor/tag: `site-explorer-v1-accepted`
  (`69c44065f4cbc394e76f7743581805e051303d5c`).
- M12 specification: `f623ea45958ba440e429533b62406eb46e864579`.
- Initial reviewed implementation: `0a8e96a3d5d58bbb2c63534a17c96aea44d98fcf`.
- Initial adversarial findings record: `f4e0bb5`.
- Repair: `f17a9f437e9b4d6e906b316773e50191c8a51db7`.
- Repair re-review record: `6a4737e`.
- Intended acceptance tag: `local-data-v1-accepted`.

## Completed

- Added an owner-scoped artifact-manifest endpoint that re-verifies job,
  request, canonical result BLOB/hash, manifest, descriptors and the full
  content-addressed artifact tree before serving bytes.
- Added bounded browser streaming with canonical path, media type, signed size,
  content length and SHA-256 verification before any file is downloadable.
- Added deterministic complete ZIP packaging with unchanged Kernel bytes,
  reserved-name protection, code-point path order and fixed ZIP timestamp.
- Added strict canonical `openfusionlab_case` JSON import/export, explicit “not
  recomputed” evidence semantics and restoration through normal validation.
- Added IndexedDB v1 history capped at 20 records, 5 MiB per record and 50 MiB
  total, with repository-boundary validation, migration failure, load, delete
  and clear behavior. No session, password, cookie, CSRF or Cloudflare secret is
  stored.
- Added presentation-only SVG/PNG and an independent exact-GEQDSK job using the
  fully disclosed repository-accepted physical preset.
- Bound exact-GEQDSK response currents to finite ordered request deltas,
  `baseline + delta` and the retained visible exact result.
- Hardened strict case schemas against normalized secret aliases and unknown
  nested fields, and rejected C0/DEL artifact paths.
- Corrected the per-job browser mock state machine and froze separately
  inspected GEQDSK progress/success evidence.
- Kept COCOS 3, signs, normalization, `2*pi`, current domain, Python Kernel,
  original sources, accepted outputs and canonical gfile unchanged.

## Tests

```text
Web unit and production build
63 passed; generated-contract, TypeScript, Vite and strict-CSP checks passed
Initial JS: 680.23 kB minified / 134.55 kB gzip (M13 performance item)

Complete Chromium product suite
41 passed in 1.1 minutes; 0 skipped

Detached repair re-review at f17a9f4
fresh npm ci (131 packages); 67 formal/attack browser tests;
12 focused service storage/result attacks; 8 M12 browser workflows

Complete repository
455 passed, 1 skipped in 631.19 s

Original source checksums
all 3,618 entries PASS

Canonical gfile
878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5

Dependency audit
0 production vulnerabilities; 0 complete dependency vulnerabilities

Architecture
one Python Kernel true; browser scientific rewrite false; exact concurrency 1
```

The one skip is the inherited FreeGS 0.8.2 critical-point environment bound to
Python 3.12/NumPy 1.26.

## Adversarial findings

- F001 resolved: exact-GEQDSK current truth is bound to the submitted deltas and
  visible exact state.
- F002 resolved: re-hashed secret aliases and unknown nested case fields fail at
  import and the IndexedDB write boundary.
- F003 resolved: NUL, C0 and DEL artifact/ZIP paths fail before packaging.
- F004 resolved: job polling is per admission and progress/success images are
  byte-distinct (`1d00c5…1220` versus `23c071…c84c`).
- Open Critical: 0. Open Major: 0. Open Minor: 0.

## Known limitations and release blockers

- The service verifies `result_sha256` over the original Python canonical BLOB;
  JavaScript does not claim byte-equivalent numeric reserialization. Downloaded
  manifest and artifact hashes are recomputed over actual bytes.
- Imported record hashes provide integrity, not signatures or service download
  authorization.
- Kernel v1 qualifies one interactive case. Other paper cases remain validation
  evidence, not selectable product claims.
- Initial route payload, real-service golden parity, Firefox/WebKit,
  accessibility/manual visual matrix and measured performance are M13 gates.
- The exact-X GEQDSK Q endpoint remains the documented last-interior hold.
- Cloudflare Pages/Tunnel/DNS and production `.env` secrets remain untouched;
  deployment starts only after M13 acceptance.
- The campus desktop remains one availability domain. M14/M15 require tested
  backup/restore/migration, secret rotation, rollback and host-loss behavior.
- Raw POP directories/PDF are expected untracked immutable workspace inputs and
  must never be staged, moved, edited or deleted.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, current-domain certificate or failure semantics.
- The single independently callable Python scientific Kernel without a reviewed
  ADR and new scientific qualification.
- Capability/request/result/state binding, preview-versus-equilibrium labels,
  stale evidence, error-code and verified-data integrity contracts.
- Secret values: never print, commit, log, embed in browser assets or downloaded
  cases. Read `.env` only during explicit M14 deployment, with redaction.

## Next recommended milestone

Start M13 from `local-data-v1-accepted` on a dedicated branch:

1. freeze a field-by-field Python Kernel → service → serialized bytes → browser
   semantic parity matrix, including failure states and non-square grids;
2. exercise GEQDSK through the accepted independent readers without copying
   third-party implementations into browser code;
3. qualify Chromium, Firefox and WebKit across desktop/tablet/mobile/reflow,
   keyboard, axe, 200% zoom, reduced motion and deterministic visual states;
4. measure first-load chunks, memory, preview latency, exact queue/poll/cancel,
   download/package and history behavior against explicit budgets;
5. run detached parity/security/aesthetic adversarial review, repair every open
   Critical/Major finding and repeat the complete repository gate.

M13 must not add or port a scientific solver. After M13 acceptance, M14 may
containerize the same Python Kernel/service/data boundary and deploy the static
site through Cloudflare Pages plus outbound Tunnel.
