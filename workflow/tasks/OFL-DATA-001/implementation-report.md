# OFL-DATA-001 — implementation report

## Implemented outcome

M12 delivers verified local scientific-data workflows without adding a second
scientific implementation. A successful owner job exposes the exact Python
Kernel manifest only after a complete service-side bundle audit. The browser
then verifies manifest identity and every file's canonical path, media type,
signed size and SHA-256 before an individual download or complete deterministic
ZIP is created.

The authenticated Explorer now also offers:

- a fully disclosed repository-generated exact-GEQDSK physical preset and an
  independent same-state `exact_geqdsk` job;
- strict versioned case JSON export/import, labelled not recomputed;
- bounded non-secret IndexedDB v1 history with load/delete/clear behavior;
- presentation-only SVG and PNG snapshots;
- explicit progress, failure and cancellation for jobs and downloads.

The browser contains no Solov'ev, Grad–Shafranov, Green-function, PF-matching,
continuation, SI-profile, q-profile or GEQDSK-writing algorithm. All scientific
files remain unchanged Python Kernel bytes.

## Traceability

| Requirement | Implementation | Evidence |
|---|---|---|
| Real owner-scoped Kernel manifest | `Database.bundle_for_job`, `read_verified_manifest`, API route | owner/state plus manifest/file/symlink/DB/job/result/storage mutation tests |
| Bounded verified file download | `ApiClient.binary`, `verifyKernelManifest`, `verifyArtifactDownload` | stream ceiling, content-length/body/media/hash/path attacks and browser no-download assertion |
| Complete deterministic ZIP | `createVerifiedZip` with pinned `fflate` | fixed local DOS epoch, lexical code-point order, reserved names, unchanged bytes and repeat-byte equality |
| Strict case record | `caseRecord.ts` | canonical JSON/hash, capability/request/job/state/current/artifact/secret mutation tests |
| Bounded local history | `history.ts` | persistence, repository-boundary validation, atomic trim to 20, load/delete/clear and unavailable-history UI |
| Explicit exact GEQDSK | generated accepted preset, `geqdsk.ts`, separate job UI | complete preset SHA, same-state/current/config/production truth and gfile identity tests |
| Presentation exports | serialized returned SVG and canvas PNG | real Chromium SVG and PNG download tests; clear presentation-only labels |
| Truthful async UI | `DataWorkspace.tsx`, Explorer exact-state binding | tamper, cancel, GEQDSK queue/success, stale/import restore and responsive tests |
| One-Kernel boundary | extended architecture checker | approved `fflate` placement, forbidden scientific/browser-WASM mutations and one Python Kernel pass |

## Immutable implementation

- Accepted M11 base: `69c44065f4cbc394e76f7743581805e051303d5c`.
- M12 specification: `f623ea45958ba440e429533b62406eb46e864579`.
- Feature implementation: `ba216ce00b53e7cc1af704aad6a3d6dd159e64ed`.
- Reviewed implementation ref: `0a8e96a3d5d58bbb2c63534a17c96aea44d98fcf`.
- Accepted GEQDSK physical-config SHA-256:
  `8a9c71bcf8c7e4c20c55a0da3364671d4f068cccd48f882dabee804b7bfb8679`.
- Canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Reproducible environment and dependencies

- Node.js 24.18.0, npm 12.0.1 and project-local Python 3.14.4.
- New runtime dependency: exact-pinned `fflate` 0.8.2 for packaging only.
- New development dependency: exact-pinned `fake-indexeddb` 6.2.5.
- Existing React/Vite/TypeScript/Playwright/Ajv/D3 dependencies remain pinned by
  `web/package-lock.json`; source, scope and license are recorded in
  `docs/WEB_CLIENT_ARCHITECTURE.md`.
- `npm audit --omit=dev --audit-level=low` and complete `npm audit` both
  reported zero known vulnerabilities on 2026-07-16.

## Validation results

| Command/check | Result |
|---|---|
| `npm --prefix web run test:unit` | 50 passed across 13 files |
| `npm --prefix web run build` | passed contract drift, TypeScript, Vite and strict CSP checks; 679.24 kB initial minified JS / 134.31 kB gzip |
| pinned Chromium `npm --prefix web run test:e2e` | 41 passed in 1.1 minutes, no skips; strict zero-pixel screenshots |
| `pytest tests/kernel tests/service tests/workflow -q` | 130 passed in 98.80 s |
| `pytest tests/service -q` | 62 passed in 11.41 s |
| single-Kernel architecture checker | passed; 31 browser runtime files, seven reviewed runtime dependencies, no browser scientific Kernel |
| `sha256sum -c reference/original_checksums.sha256` | all 3,618 original-source entries passed |
| dependency audit | zero known production or development advisories |
| canonical gfile | unchanged at the SHA-256 above |
| manual visual inspection | verified-data desktop/mobile, invalid import, history, GEQDSK progress/success and normalized stale states inspected |

## Implementation-time falsification and repair

The following defects were found before freezing the review ref:

1. The first client read the whole response before enforcing the byte ceiling.
   It now reads the response stream incrementally and cancels before exceeding
   the signed descriptor or 5 MiB manifest ceiling.
2. The manifest endpoint initially checked bundle files but not every job/result
   database identity. It now cross-checks job kind/request, canonical result
   BLOB hash, operation, request, manifest and descriptors against the real tree.
3. `fflate` treated cross-JavaScript-realm `Uint8Array` fixtures as directory
   objects. Bytes are re-homed through its own binary helpers before packaging.
4. `package-manifest.json` was not in the initial reserved-name collision set.
   All three browser-reserved names now fail before packaging.
5. An exported history function could receive an already-forged runtime object.
   The repository now re-parses and validates canonical case bytes at the write
   boundary before opening the write transaction.
6. Download/GEQDSK cancellation errors could become unhandled promises. Both
   workflows now expose explicit cancellation/failure state and create no stale
   package.
7. Visual tests used production smooth scrolling and could capture at
   `scrollY=2` after focusing a lower input. The fixture now blurs, disables
   scroll anchoring/smoothing, asserts exact zero, loads both local fonts and
   retains the strict zero-pixel threshold.

## Known boundary for review

`result_sha256` is verified by the service against the original Python
canonical result BLOB and transported as the job identity. The browser does not
claim to reproduce that byte hash by re-serializing a parsed JavaScript object,
because valid Python/JavaScript numeric encoders differ (`1.0`/`1` and exponent
spelling). Manifest and file hashes are recomputed over actual downloaded bytes.
Imported case-record hashes provide integrity, not a digital signature or
server authorization, and the UI labels them not recomputed.

The build reports that the initial JavaScript chunk is above Vite's 500 kB
warning because strict case import statically includes the generated standalone
response validator. This is recorded performance debt for M13, which owns route
chunking and measured budgets; it does not alter M12 integrity behavior.

## Review handoff

Review detached ref `0a8e96a3d5d58bbb2c63534a17c96aea44d98fcf`.
Attack ownership/state/storage and job/result identity; manifest/file streaming;
ZIP traversal/reserved names/order/time; case forgery and secret injection;
IndexedDB version/quota/transaction bounds; GEQDSK config/state/sign identity;
stale/import/preview authority; cancellation/object-URL cleanup; responsive,
keyboard and presentation labels. M13 deployment/parity/performance changes are
not present in this ref.
