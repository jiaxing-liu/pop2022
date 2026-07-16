# Verified local data workflows

## Authority boundary

M12 adds transport, integrity checking, packaging and local case management. It
does not add a browser scientific implementation. The Python Kernel remains the
only authority for equilibrium truth, geometry, SI conversion, profiles,
`CURRENT`, `QPSI` and GEQDSK bytes.

```text
Python Kernel successful job
  -> immutable content-addressed artifact tree
  -> owner-scoped service verification
  -> browser manifest and file verification
  -> user-selected file, package or local case record
```

The job ID is queue identity, not scientific identity. The browser binds data
to `request_sha256`, `result_sha256`, `artifact_manifest_sha256` and the Kernel
`state_id`. Imported records are evidence labelled **not recomputed**; they do
not authorize server downloads or replace current exact truth.

## Manifest and file download

`GET /v1/jobs/{job_id}/artifact-manifest` is available only to the owning
session after a job reaches `succeeded`. Before returning the exact
`manifest.json` bytes, the service checks:

1. job owner, state and result/manifest identities in SQLite;
2. the canonical content-addressed bundle location;
3. the database descriptor list against the manifest;
4. every regular file's path, media type, size and SHA-256;
5. absence of symlink substitution (`O_NOFOLLOW` is used where available);
6. the manifest bytes against the published manifest SHA-256.

The browser then independently verifies the manifest SHA-256, canonical JSON,
format/Kernel/operation/request identity and the complete ordered descriptor
list returned in the schema-valid Kernel result. Paths must be unique canonical
relative POSIX paths. Absolute paths, empty/dot/parent segments, backslashes,
queries and fragments are rejected.

Individual files are fetched with credentials and streamed under a hard memory
ceiling. The manifest ceiling is 5 MiB; a file stream may not exceed its signed
descriptor size, which is itself bounded by the service-published per-artifact
limit. The browser checks media type, optional `Content-Length`, actual byte
length and SHA-256 before it creates a Blob download. A mismatch creates no
download.

## Complete verified ZIP

The browser creates a package only after every Kernel file verifies. It never
rewrites scientific file content. Entry order is lexical and timestamps are
fixed at the ZIP epoch so identical inputs produce identical bytes.

The package contains:

- unchanged Kernel artifacts at their original paths;
- the exact Kernel `manifest.json` returned by the service;
- `openfusionlab-case.json`, the browser case record;
- `package-manifest.json`, a separate browser package index.

`package-manifest.json` records package format/version, Kernel manifest SHA,
exact state ID and sorted path/size/SHA-256 entries for every non-recursive
file. Reserved-name collisions, missing/reordered artifacts and a total
uncompressed size above 512 MiB fail closed. The package manifest is not
presented as the Kernel manifest.

## Case record v1

The JSON format is `openfusionlab_case` version `1.0.0`. It contains the full
accepted capability identity, complete exact request, job/result/manifest
identities, complete schema-valid Kernel response, exact artifact descriptors,
an origin label, timestamp and user-facing label. It never contains a password,
cookie, CSRF token or Cloudflare secret.

`record_sha256` is SHA-256 over deterministic sorted-key JSON with the hash
field omitted. On import, the client enforces the 5 MiB limit, canonical JSON,
exact top-level keys, version, record hash, accepted case/certificate/anchor/PF
order, request deltas, job kind, result and manifest identities, Kernel response
schema, exact operation truth, state/current binding and descriptor identity.
Unknown or secret-like fields fail closed.

The record hash detects accidental or unacknowledged mutation; it is not a
signature and does not authenticate who produced an imported file. Likewise,
the browser treats `result_sha256` as the identifier already verified by the
local service against the original Python canonical result BLOB. It does not
re-serialize parsed numbers in JavaScript and claim to reproduce that Python
byte hash: valid Python and JavaScript JSON encoders differ for values such as
`1.0` and exponent spelling. Manifest and artifact SHA-256 values are verified
over the actual downloaded bytes. A future cross-origin result-byte verifier
would require a dedicated endpoint for the original canonical result bytes.

A valid import is shown as **Imported record — not recomputed**. “Restore
inputs” copies only signed current deltas into the normal input reducer, where
current-domain validation and a fresh preview are required. It does not install
imported flux, geometry or truth as current output.

## IndexedDB v1

The optional local database is `openfusionlab-equilibrium`, version 1, with a
`cases` object store keyed by `record_sha256` and indexes on `saved_at_utc` and
`state_id`.

Bounds are explicit:

- at most 20 records;
- at most 5 MiB canonical JSON per record;
- at most 50 MiB logical total;
- no binary scientific artifacts or authentication material.

Save, validation and oldest-first trimming occur in one read-write transaction,
so quota/transaction failure cannot leave a partially accepted record. A newer
unknown database version and blocked/failed creation are rejected; no
destructive migration is attempted. History failure is isolated from compute
and verified downloads. Users can load, delete one or explicitly clear all
records.

## Exact GEQDSK workflow

The browser offers one fully disclosed accepted physical preset generated from
`reference/inputs/kernel_v1/exact-geqdsk-zero.request.json`. The generated
record is build-checked and includes its canonical SHA-256. It discloses R0,
B0, RCENTR, BCENTR, toroidal-field/current signs, Wb/rad and no-extra-`2*pi`
flux convention, pressure/F references, rectangular grid/domain, limiter mode
and q boundary policy.

The browser submits an independent `exact_geqdsk` job with the same accepted
certificate, anchor and visible signed current deltas. It validates that the
successful response is production-ready and has the same exact state/currents
as the visible normalized exact result before enabling GEQDSK artifacts. A
preview, stale result, imported record or hidden physical-config mutation
cannot enable export.

## Presentation exports

SVG and PNG snapshots are generated from the already validated displayed plot
and are labelled **presentation only**. They are not listed in the Kernel
manifest, do not claim scientific-file provenance and are not substitutes for
the numeric grid, LCFS or GEQDSK.

## Failure and privacy behavior

- 401 clears the in-memory session and returns to login.
- Owner/not-found, non-success, integrity, offline and abort states are kept
  distinct; stale files are never substituted.
- Blob object URLs are revoked after a browser-compatible delay.
- No result, case, credential or token is written to local/session storage.
- IndexedDB unavailability is visible but does not disable exact compute or
  verified downloads.

## Verification

```bash
python -m pytest tests/service -q
npm --prefix web run test:unit
npm --prefix web run build
npm --prefix web run test:e2e
python scripts/check_single_kernel_architecture.py
```

Tests cover ownership/state/tamper/symlink service attacks; manifest, path,
length, media and hash mutation; deterministic ZIP contents; case-record
forgery; IndexedDB bounds and transaction behavior; GEQDSK preset/state binding;
download/import/history UI states; keyboard, mobile/reflow and deterministic
visuals. Firefox/WebKit, real-service golden parity and performance budgets are
M13 work.
