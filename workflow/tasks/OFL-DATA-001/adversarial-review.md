# OFL-DATA-001 — detached adversarial review

## Review target and independence

- Immutable implementation: `0a8e96a3d5d58bbb2c63534a17c96aea44d98fcf`.
- Detached worktree: `/tmp/openfusionlab-m12-review-0a8e96a`.
- Dependency state: fresh `npm ci --ignore-scripts --no-audit --no-fund`
  installed 131 lockfile packages.
- Reviewer role: data-integrity, service-storage, browser-authority,
  async-state, persistence and production-visual adversary.

The review reconstructed requirements from the specification and read the
service DB/publication path, browser verifier/package/case/history/GEQDSK path,
generated preset, UI state, mocks and test oracles directly. Temporary attack
tests existed only in the detached worktree and were not copied into the
implementation branch.

## Replayed evidence

| Check | Detached result |
|---|---|
| fresh lockfile install | 131 packages installed |
| formal plus temporary Vitest | 54 passed across 14 files; four temporary tests deliberately proved acceptance defects |
| production build | passed; strict contract/CSP checks; 679.24 kB initial JS / 134.31 kB gzip |
| pinned Chromium M12 data suite | 8 passed in 21.7 s |
| augmented manifest endpoint | 12 passed, including result SHA and re-hashed result-descriptor DB attacks |
| single-Kernel architecture | passed; no browser scientific Kernel, one exact worker |

The main immutable implementation evidence separately records 41/41 Chromium
tests, 130 relevant Python tests, all 3,618 source checksums and the unchanged
canonical gfile. The detached review did not trust those green results as proof
that the test oracles were complete.

## Adversarial attacks

1. Changed one `exact_geqdsk` request delta while returning the old accepted
   exact state/current and otherwise valid production-ready response. The
   browser accepted it because it compared response currents only to the visible
   exact state, not to `baseline + request deltas`.
2. Added `request.payload.csrfToken` to a case, recomputed the browser record
   hash, imported it and wrote it through the public IndexedDB repository. Both
   operations succeeded because secret detection compared only exact
   snake-case keys and the request structure allowed unknown fields.
3. Added other unknown request-payload and artifact-descriptor fields, recomputed
   the record hash and imported it. “Strict” import accepted both.
4. Passed `folder/\0result.json` through `canonicalArtifactPath`; it was accepted
   as a ZIP entry candidate. POSIX dot/traversal defenses do not make control
   characters safe for ZIP consumers.
5. Compared the committed GEQDSK progress and success screenshots. They have the
   identical SHA-256
   `23c071536b9da6b79ac7e179f6868071e1cc25ba5e2d7cba9a751f76278dc84c`.
   The mock uses a poll counter shared across jobs, so the GEQDSK job becomes
   successful on its first poll and screenshot retry captures success under the
   progress filename.
6. Mutated stored manifest, manifest symlink, artifact content, descriptor DB,
   storage path, bundle operation, job request, result bytes, result SHA and a
   result descriptor whose result hash was recomputed. All twelve focused
   server attacks failed closed as intended.
7. Replayed oversized streamed body, lying `Content-Length`, media/hash/length,
   reserved package names, reorder/duplicate descriptors, forged record hash,
   IndexedDB write-boundary secret, GEQDSK state/current/artifact, stale/import
   authority, download cancellation and mobile/reflow defenses already present.
8. Audited runtime dependencies and scope. `fflate` 0.8.2 is MIT and packaging-
   only; `fake-indexeddb` 6.2.5 is Apache-2.0 and development-only. No Kernel,
   source convention, GEQDSK writer, original input or frozen output changed.

## Findings

### OFL-DATA-001-F001 — Major — resolved

**An exact-GEQDSK response is not bound to its submitted current deltas.** In
`web/src/data/geqdsk.ts`, response currents are compared to `acceptedExact`, but
the expected `capability.baseline_currents_hat + request deltas` is never
computed. A request for a different state can therefore be paired with the old
visible state and enable verified GEQDSK downloads if the transport response is
otherwise internally consistent.

Resolution: `f17a9f4` validates finite ordered request deltas, computes
`baseline + delta`, and requires the GEQDSK result currents to equal both that
value and the visible exact result. Direct request mutation now fails closed.

### OFL-DATA-001-F002 — Major — resolved

**Strict case import and the IndexedDB boundary allow unknown and secret-bearing
fields.** `assertNoSecrets` misses camelCase/separator variants such as
`csrfToken`, while request/payload and raw artifact descriptors do not use
exact-key checks. A re-hashed record containing CSRF-labelled material survives
both import and `saveHistoryCase`.

Resolution: `f17a9f4` canonicalizes secret-like field names, applies exact-key
schemas to requests, operation-specific payloads, current maps and raw artifact
descriptors, and preserves full parsing at the IndexedDB write boundary.
Re-hashed camel/snake/hyphen secrets and unknown nested fields are regressions.

### OFL-DATA-001-F003 — Major — resolved

**ZIP path validation accepts control characters.** The current canonical POSIX
checks reject traversal, slash variants, query and fragment forms but accept NUL
and C0/DEL characters. Such entry names can be truncated or interpreted
differently by ZIP tools and violate the promised safe portable package.

Resolution: `f17a9f4` rejects all C0 and DEL characters in the shared canonical
path guard before request construction or ZIP assembly, with NUL, newline, tab
and DEL regressions.

### OFL-DATA-001-F004 — Major — resolved

**The claimed GEQDSK progress visual evidence is actually a success image.** The
progress and success baselines are byte-identical because `mockService.ts`
counts polls globally rather than per active job. Functional status assertions
do not repair the false visual oracle.

Resolution: `f17a9f4` resets a per-job poll counter, keeps GEQDSK pending for a
stable progress composition, asserts live progress/success bytes differ and
replaces only the progress baseline. Manual inspection confirms a running and
a verified-success composition. Their SHA-256 values are respectively
`1d00c52c61f01fa2c9eedb25e8aefac0b1141c3db0ccfab7922c611593501220`
and `23c071536b9da6b79ac7e179f6868071e1cc25ba5e2d7cba9a751f76278dc84c`.

## Initial review decision

**CHANGES_REQUIRED.** Open Critical: 0; Major: 4; Minor: 0.

The 679.24 kB initial JS chunk is a measured M13 performance item caused by the
strict import path's static standalone schema validator. Python/JavaScript
canonical result-byte equivalence is also intentionally not claimed without a
raw canonical-result endpoint. Both are documented boundaries rather than M12
integrity-pass claims. No frozen physics, COCOS, sign, unit or `2*pi` finding was
observed because M12 did not change those surfaces.

Repair must occur on the feature branch, add regressions for F001–F004, create a
new immutable fix commit and replay the original detached attacks before M12 can
be accepted.

## Detached repair re-review

- Immutable repair ref: `f17a9f437e9b4d6e906b316773e50191c8a51db7`.
- Fresh detached worktree and `npm ci`: 131 exact lockfile packages installed.
- Formal plus temporary attack tests: 67 passed across 14 Vitest files.
- Original attacks replayed: request-current mismatch, re-hashed camelCase
  secret through import and IndexedDB, unknown payload/descriptor fields, NUL
  path and identical visual-state evidence all failed closed.
- Service-side attacks: 12 passed, covering manifest, symlink, artifact,
  descriptor DB, storage path, bundle operation, job request, result body,
  result SHA and re-hashed result-descriptor mutations.
- Production build and single-Kernel architecture check passed. The documented
  680.23 kB initial JS / 134.55 kB gzip M13 performance item remains.
- All eight M12 Chromium data workflows passed in 22.8 s with the repaired
  deterministic visual oracle.

Final re-review verdict: **READY_FOR_ACCEPTANCE; no open Critical, Major or
Minor finding.**
