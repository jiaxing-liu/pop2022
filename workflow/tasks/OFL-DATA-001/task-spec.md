# OFL-DATA-001 — verified downloads, import and local history

## Goal

Deliver M12 without creating a second scientific implementation: users can
download every immutable Python-Kernel artifact, obtain a verified complete ZIP,
request the accepted explicit SI/GEQDSK preset, export/import a versioned case
record and keep a bounded non-secret recent-case history in IndexedDB.

## Accepted predecessor

- Base/tag: `site-explorer-v1-accepted` at
  `69c44065f4cbc394e76f7743581805e051303d5c`.
- One scientific authority: `solver.kernel` v1 on the local service.
- Interactive case/domain/conventions: the M11-frozen `symmetric_baseline`,
  certificate/anchor/group order, COCOS 3 and no-extra-`2*pi` contract.
- Existing API: owner-scoped succeeded jobs and hash-reverified artifact streams.

## Scope in

1. Owner-scoped download of the actual Kernel artifact manifest after a full
   server-side bundle verification.
2. Browser download of individual scientific artifacts only after descriptor
   path/media type/size/SHA-256 verification.
3. A complete ZIP containing unchanged Kernel files, original Kernel manifest,
   a browser case record and a separate package manifest that hashes every
   included non-recursive file.
4. Explicit normalized exact-result files and an explicit accepted physical
   preset for `exact_geqdsk`; no hidden physical scale.
5. Browser SVG and PNG snapshots of the returned plot, labelled presentation
   artifacts rather than Kernel scientific files.
6. A versioned `openfusionlab_case` JSON record binding accepted capability,
   complete request, job/result hashes, Kernel response, artifact descriptors
   and local-record hash.
7. Strict import with size, JSON, version, exact-operation, capability,
   request/result/state/hash and field-order validation before inspection or
   input restoration.
8. IndexedDB v1 storage for bounded non-secret case records plus list/load,
   delete, clear, quota/availability diagnostics and deterministic migration.
9. Responsive data controls, progress, cancellation/failure truth, keyboard and
   screen-reader semantics.

## Scope out

- Scientific computation, profile construction, GEQDSK writing, q calculation,
  SI conversion or ZIP generation inside the Python Kernel beyond its existing
  artifact writer.
- User-defined physical-scale/profile/limiter/q settings in the first M12 UI;
  only the complete visible accepted preset is offered.
- Uploading imported files to the server, shared/server-side case libraries,
  accounts, cloud object storage or synchronization.
- Storing passwords, cookies, CSRF tokens, raw session state or Cloudflare
  secrets in IndexedDB/localStorage/sessionStorage.
- Cloudflare, DNS, Tunnel, deployment, Firefox/WebKit qualification or M13
  golden/performance acceptance.

## Data authority and truth rules

- A browser download never becomes trusted because `fetch` succeeded. The
  browser verifies the Kernel manifest SHA, manifest identity/descriptors and
  every file's byte length and SHA-256 before enabling a Blob download.
- A service manifest response is owner-scoped, succeeded-job-only, `no-store`,
  verified against database operation/request/manifest identity and the complete
  immutable artifact tree before bytes are returned.
- Imported/saved evidence is labelled `Imported record — not recomputed` and
  never changes the current exact-job truth or grants download authorization.
- Restoring imported inputs triggers normal current-domain validation and a new
  preview. It does not silently install imported arrays as current compute.
- Artifact descriptor paths are canonical relative POSIX paths: no absolute,
  empty, dot, parent, backslash, query or fragment form; duplicates are rejected.
- Exact normalized downloads may follow an `exact` result. GEQDSK is available
  only after a separately successful `exact_geqdsk` job whose state/currents
  match the visible exact result and whose `production_ready` truth passes.

## Explicit GEQDSK preset

The build copies the full accepted physical configuration from
`reference/inputs/kernel_v1/exact-geqdsk-zero.request.json`. The UI discloses at
least R0, B0, RCENTR, BCENTR, current/toroidal-field signs, flux/`2*pi`
conventions, pressure/F references, NW/NH, domain, limiter mode and q boundary
policy before submission. The request includes that complete mapping and a
generated accepted SHA-256. A mismatch fails closed; no field is filled by a
runtime hidden default.

## Browser case record v1

Top-level exact fields:

- `format`, `format_version`, `record_sha256`, `saved_at_utc`, `label`;
- accepted `case_id`, domain certificate, exact anchor and ordered PF groups;
- complete `exact` or `exact_geqdsk` request;
- job ID/kind/result SHA/artifact-manifest SHA;
- complete schema-valid Kernel response;
- exact ordered artifact descriptors;
- source service origin label (origin only, never cookies/tokens).

`record_sha256` hashes the deterministic sorted-key JSON value with
`record_sha256` omitted. It protects the browser record, not the underlying
physics; Kernel request/state/manifest/file hashes remain separately mandatory.
Unknown top-level fields, nonfinite values, duplicate descriptor paths and
unsupported versions are rejected.

## IndexedDB contract

- Database: `openfusionlab-equilibrium`; version 1; object store `cases` keyed by
  `record_sha256`; indexes `saved_at_utc` and `state_id`.
- Maximum 20 records, 5 MiB canonical JSON per record and 50 MiB logical total.
  Oversized records fail explicitly; oldest records are trimmed only after a
  successful new transaction and the UI reports trimming.
- Stored data is the validated browser case record plus a small local label;
  binary scientific artifacts are not duplicated into IndexedDB.
- Delete one and clear all require explicit user actions. An unavailable,
  denied, corrupt or quota-exceeded IndexedDB disables history without blocking
  compute or verified downloads.
- Version upgrades are transaction-only and fail closed; no destructive
  migration is silently performed.

## ZIP/package contract

- Kernel files retain original relative paths and bytes.
- `manifest.json` is the exact server-returned Kernel manifest.
- `openfusionlab-case.json` is the validated case record.
- `package-manifest.json` lists package format/version, Kernel manifest SHA,
  exact state ID and sorted `{path,size_bytes,sha256}` entries for every file
  except itself. It never claims to be the Kernel manifest.
- ZIP entry names are path-validated and unique; fixed timestamps make tests
  deterministic. ZIP creation happens only after all source bytes verify.

## Failure semantics

- Manifest/file 401 expires the session; 404 is owner/not-found; 409 integrity
  failure is fatal and produces no Blob/ZIP.
- Abort, offline, size mismatch, hash mismatch, media mismatch, malformed
  manifest/import, quota/IndexedDB failure and GEQDSK job failure have stable
  codes plus human messages.
- Failed/stale/imported results never reuse an old artifact list as current.
- Object URLs are revoked; download buffers are bounded by the published
  per-artifact service ceiling and package total ceiling.

## Implementation slices

1. Manifest service endpoint/database lookup and integrity tests.
2. Accepted GEQDSK preset generation and transport validation.
3. Browser byte/hash/manifest verifier and individual downloads.
4. Deterministic package manifest and ZIP assembly.
5. Case-record schema/parser/hash and import/export.
6. IndexedDB repository and lifecycle UI.
7. Exact-GEQDSK job state and verified artifact UI.
8. SVG/PNG presentation export and responsive/accessibility states.

## Adversarial review plan

The detached reviewer must independently attempt:

- foreign-owner, non-succeeded, traversal, symlink, DB/storage and manifest
  identity attacks on the new endpoint;
- valid-looking but stale manifest SHA, descriptor reordering/duplication,
  content-length lies, byte tamper, extra/missing ZIP file and zip-slip names;
- forged case-record hash, capability, request delta/order, exact state, job
  kind, result hash, artifact list and imported equilibrium claim;
- IndexedDB stale-version, blocked upgrade, quota, partial transaction, record
  count/size and secret-field injection;
- hidden physical-config mutation, GEQDSK state/current mismatch and improper
  preview/stale/import export enablement;
- download cancellation, double click, object-URL cleanup, mobile/reflow,
  keyboard and no-history/storage-denied behavior.

## Done when

- Every server manifest/file download and every browser Blob/ZIP is verified by
  executable content-identity tests.
- Exact and exact-GEQDSK artifact workflows work end to end with truthful status.
- JSON record export/import round-trips and mutations fail closed.
- IndexedDB persists across reload, migrates v1, trims bounds and supports
  list/load/delete/clear without secrets.
- Presentation SVG/PNG and scientific files are clearly distinguished.
- Unit/service/browser/accessibility/responsive tests pass; complete relevant
  Python tests and one-Kernel architecture pass.
- Detached review has zero open Critical/Major finding; M13–M15 are not started.
