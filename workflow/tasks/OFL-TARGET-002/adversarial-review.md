# OFL-TARGET-002 — detached adversarial review

## Review boundary

- Reviewed ref: `0b3d77a`
- Base ref: `26ba7e602cfaa489c71e5613544431bad8c799ee`
- Detached worktree: `/tmp/ofl-target-review`
- Mode: detached, specification-first, read-only implementation review
- Frozen science: no equation, normalization, sign, COCOS, `2*pi`, accepted
  current domain, original source, or canonical GEQDSK change was permitted

The review reconstructed the optional-export and result-identity boundaries from
the frozen task specification, contract schemas, service parent/child boundary,
browser state machine, and raw artifact descriptors. Existing passing tests were
treated as attack targets rather than correctness evidence. The implementation
worktree was not edited during this pass.

## Checks performed

1. Traced the compact target request through server reconstruction, canonical
   JSON/database storage, Kernel request hashing, response provenance, signed
   manifest installation, browser parsing, and verified download.
2. Compared current-group identity as a set after sorting, reversal, omission,
   duplication, and addition; separately checked that preset order is only a
   presentation convention.
3. Attacked optional GEQDSK omission, unexpected inclusion, wrong config hash,
   missing component, duplicate path, child failure, missing artifact directory,
   and parent/child request mismatch.
4. Checked stale-result behavior when the same unchanged target is submitted a
   second time and the new job queues, runs, or fails.
5. Rechecked COCOS 3, Wb/rad, signs, no-extra-`2*pi`, `(Z,R)` internal grids,
   R-fastest GEQDSK serialization, external-reader evidence, and frozen gfile
   SHA-256.
6. Inspected experimental-versus-production wording, explicit scale, condition
   warning, asymmetric X points/coils, keyboard controls, responsive snapshots,
   and descriptor-bound downloads.

## Findings

### TARGET-F001 — Major — a newly admitted same-revision job leaves the old result visually current

`web/src/explorer/TargetDesignPage.tsx:251-266` stores the new request and job
but does not invalidate `resultRevision`. `currentResult` is keyed only to the
input revision, so resubmitting unchanged inputs leaves the previous result,
diagnostics, and artifact buttons in the current-result rail while the new job
is queued or running. The download handler silently refuses because the new job
is not succeeded, but the UI still presents old evidence as if it belonged to
the new computation.

This violates the stale-result and failure-truth requirement. On successful job
admission, invalidate the current-result binding while retaining the old result
only in the explicitly labelled retained/stale state. Add a browser regression
that solves once, resubmits the same revision, observes no current download
buttons during the second job, and then observes the new result after success.

### TARGET-F002 — Major — optional forward GEQDSK can report success without an artifact destination

`solver/kernel/facade.py:79-83` requires an out-of-band artifact directory for
`exact_geqdsk` only. A valid `forward` request containing `physical_config` can
therefore run without `artifact_directory` and return a successful equilibrium
with zero artifacts and no manifest. The detached reproduction returned
`status=success_with_warnings`, `success=true`, `artifact_count=0`, and
`manifest=null`.

This silently violates the opt-in export contract. Require a fresh artifact
directory for forward requests that contain `physical_config`, fail with the
stable `artifact_output_required` status before executing science, and add a
Kernel regression that proves no backend or stale artifact can be used.

### TARGET-F003 — Major — the service parent does not bind optional export provenance to the admitted request

`service/worker.py:292-297` validates the child response using only operation and
Kernel request SHA even though the admitted request remains available.
`service/artifacts.py:68-98` checks generic forward truth, status, case, and
input identity, but it neither requires nor forbids `physical_config_sha256` and
the exact three `experimental_geqdsk/*` paths according to that request. A
schema-valid child bundle can therefore add experimental artifacts to an
ordinary request, or omit/mis-bind them for an opted-in request, and still cross
the parent installation gate. Browser validation catches some variants, but API
and non-browser clients would already see a succeeded server job.

Derive the expected canonical physical-config SHA from the admitted request in
the parent worker and pass it to response validation. For normal forward jobs,
forbid optional-export provenance and paths; for opted-in jobs, require the
exact SHA and exact three experimental paths. Always require the coil-current
CSV and reject duplicate artifact paths. Add parent-boundary mutations for
unexpected, missing, and wrong optional-export evidence.

## Review verdict

The reported asymmetric failure is correctly diagnosed as order-sensitive
browser identity, not a scientific solve failure, and the new generic GEQDSK
path preserves the frozen physics conventions. However, the three Major
findings create credible stale-result or false-success publication paths. They
block acceptance and deployment until a separate repair commit adds executable
regressions and a detached focused re-review resolves every finding.

## Focused re-review of `6b61c85`

The repair was checked out in a new detached read-only worktree. The reviewer
reran the original no-artifact-destination attack, ordinary forward parent-gate
mutations, and the real asymmetric opted-in export/parent/external-reader path;
all three passed in 67.42 seconds. The full browser run independently exercised
same-revision resubmission and hid current artifacts until the second job
succeeded. Source inspection confirmed that the worker derives the expected
config hash from the admitted request rather than trusting child provenance.

TARGET-F001, TARGET-F002 and TARGET-F003 are resolved. No Critical, Major,
Minor, or Nit finding remains open; frozen physics and the canonical gfile are
unchanged.

## Production propagation finding

### TARGET-F004 — Major — a Pages propagation race can immutable-cache the SPA fallback at a new asset URL

The first journaled production upload passed the Pages deployment API, and its
immutable `pages.dev` URL served the correct new chunk. The custom product
domain had already switched to the new `index.html`, but one referenced asset
still resolved through the prior deployment and the catch-all SPA rewrite
returned the 1,474-byte HTML document at the JavaScript URL. Because `/assets/*`
is intentionally immutable for one year, that fallback became a cache HIT. The
remote validator reported `deployed asset hash mismatch`; the expected chunk was
2,278 bytes. A query-isolated request later returned the exact expected SHA-256,
proving that upload bytes were correct and propagation had completed. An exact
URL purge was rejected with HTTP 401 because the deployment token deliberately
lacks cache-purge authority; an identical Pages redeployment did not evict the
poisoned cache key.

This can break a newly deployed route even though upload and source tests pass.
The smallest durable correction is to version the web asset namespace whenever
the web contract version changes, then make remote validation probe each asset
through an attempt-unique query before it ever fetches the canonical immutable
URL. A fallback response may poison only a disposable probe key; the validator
waits boundedly for propagation and touches the canonical key only after the
probe bytes match. Add deterministic tests for fallback-then-ready propagation,
preserve immutable caching for correctly published versioned assets, rebuild,
and deploy the new namespace.

### TARGET-F005 — Major — Python and JavaScript assign different hashes to the same target GEQDSK config

The production service publishes the Python-canonical configuration digest
`7c16cad28d4fc31bb455ccb3431f760d35c68be772aed2f55cd98aa03062c890`,
while `web/scripts/sync-contracts.mjs` recomputes
`3c47e52803dbffad79fa62d38be26570664de3ac81daad7ac830c98173f9f5cd`
after parsing the same JSON into JavaScript numbers. The physical mapping is
numerically identical. The divergence comes from lexical number serialization:
Python retains forms such as `0.0` and `2e-08`; JavaScript emits `0` and `2e-8`.
The browser correctly fails closed, but that rejects the complete capability and
makes both Explorer modes unavailable in production.

Do not change the physical configuration or weaken capability validation. Freeze
the Python-canonical digest as a repository certificate, have browser contract
generation consume that certificate, and add a Python regression that recomputes
the certificate from the tracked config. The browser must still independently
compare the full numerical mapping and reject any certificate or field mutation.

### TARGET-F006 — Major — expanded target artifact paths overflow the desktop document

The production browser completed the asymmetric normal solve, verified the
coil-current CSV, completed the opted-in GEQDSK solve, and verified both gfile
and metadata downloads. Its final layout gate then measured a 1,491-pixel
document scroll width in a 1,440-pixel viewport. Long paths such as
`experimental_geqdsk/gfile.components.npz` retain their intrinsic width inside
the narrow result rail because the artifact button and its text wrapper lack
`min-width: 0` and explicit anywhere wrapping.

Constrain artifact controls and their text wrappers to the containing grid,
wrap long path/media labels without clipping the download control, and add a
local regression that expands the complete experimental artifact list before
checking desktop and mobile document widths.

## Final focused re-review

The three production-propagation findings were repaired without changing a
physical value or accepted reference artifact:

- `TARGET-F004` is resolved by the versioned `assets/v<semver>/` namespace and
  disposable-query propagation probe. The final `v1.1.2` validator downloaded
  all 34 remotely served assets and matched the frozen 37-file bundle manifest
  before the canonical immutable keys were exercised.
- `TARGET-F005` is resolved by the tracked Python-canonical configuration
  certificate at
  `reference/expected_outputs/target_design_geqdsk_physical_config.identity.json`.
  Python recomputes the certificate from the complete mapping; the browser
  consumes that identity while still comparing every physical field and fails
  closed on field or certificate mutation. A detached tree at `c4bb580` passed
  three Python checks and three browser schema/config attacks.
- `TARGET-F006` is resolved by bounded artifact controls, `min-width: 0` and
  anywhere-wrapped path/media text. A detached tree at `d4b6003` built the
  release and passed the expanded 20-artifact desktop/mobile overflow test.

The final public Chromium journey at `https://equilibrium.openfusionlab.com`
passed four applicable scenarios in 195.93 seconds. It solved the asymmetric
preset, verified the signed coil-current CSV, opted into the experimental
GEQDSK, verified the gfile and metadata, expanded the full artifact list, ran
axe and found no horizontal overflow. The downloaded 99,573-byte non-square
gfile (`NW=65`, `NH=67`) was then read independently by FreeQDSK 0.5.2 and
eqdsk 0.8.0 with zero semantic field difference.

All six Major findings are resolved. No Critical, Major, Minor or Nit finding
remains open. COCOS 3, Wb/rad, all signs, normalization, `2*pi`, QPSI policy,
the single Python Kernel and the canonical accepted gfile remain unchanged.
