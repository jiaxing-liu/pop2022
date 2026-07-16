# OFL-MODE-001 — fresh-context adversarial review

## Review boundary

- Reviewed ref: `685ffb5`
- Base ref: `b4fb70d6ef23f50fe4fe66b4035445553817394c`
- Mode: fresh-context, specification-first review
- Frozen physics: read-only; no equations, signs, normalization, COCOS, `2*pi`,
  accepted current domain, original source, or canonical GEQDSK change is present

The review reconstructed the request and truth boundaries from code rather than
using the implementation report as correctness evidence. It inspected the full
diff, server-side preset reconstruction, database migration, Kernel response
gate, browser parser/state machine, plot transform, downloads, and responsive
evidence. Existing tests were treated as attack targets, not proof by themselves.

## Checks performed

1. Sent the conceptual mutations that the strict compact request must reject:
   unknown fields, non-finite/bool numbers, forged preset hash, changed immutable
   grid/solver, reordered filaments, broken symmetry, envelope entry, and coil
   collision.
2. Traced compact request SHA, reconstructed Kernel request SHA, result request
   identity, case/input provenance, artifact manifest, and public job fields.
3. Audited schema-v2-to-v3 migration for row preservation, indexes, append-only
   event triggers, foreign keys, and post-migration integrity checks.
4. Checked success/failure/warning/cancel/stale state precedence and whether old
   results can be presented as current.
5. Checked `(NZ,NR)` storage, d3 row-major flattening, R-horizontal/Z-vertical
   conversion, equal physical aspect, non-square grids, and machine-view coils.
6. Checked that TypeScript contains display transforms only and no second
   coefficient, Green-function, PF-matching, LCFS, or GEQDSK implementation.
7. Inspected desktop/mobile visual evidence, 200-percent reflow, touch targets,
   focus/reduced-motion behavior, labels, signs, and non-color chart cues.

## Findings

### MODE-F001 — Major — Kernel warnings are presented as unconditional success

`truthFor` returns a green `Forward equilibrium validated` banner whenever a
current result exists and never receives `result.status` or `result.warnings`.
The result rail also omits warnings. The real tracked baseline commonly returns
`success_with_warnings` with a condition-number warning, so the production UI
hides relevant numerical evidence while claiming all diagnostics passed.

Required action: make warning status visibly dominant over success, list every
Kernel warning, and add unit/browser regressions using a real-shaped forward
response with warnings.

### MODE-F002 — Major — Target artifact downloads bypass descriptor verification

`TargetDesignPage.download` fetches bytes and immediately creates a Blob. It
does not call the existing `verifyArtifactDownload`, despite the forward result
publishing media type, exact byte length, and SHA-256. A truncated or tampered
response can therefore be downloaded under a trusted Kernel filename.

Required action: verify path, media type, content length, byte length, and
SHA-256 before download; fail visibly on mismatch; add a tampered-download
browser regression.

### MODE-F003 — Major — Non-object job JSON reaches an unhandled `.get`

The new `/v1/jobs` branch calls `body.get("operation")` before the Kernel
contract parser. `_bounded_json` accepts any valid JSON root, so an array,
string, number, or `null` raises `AttributeError` and can produce a 500 instead
of a bounded 422 contract rejection.

Required action: test the root type before inspecting `operation`, leave
scientific parsing to `KernelRequest`, and add array/scalar/null API attacks.

### MODE-F004 — Major — Forward artifact gate accepts inconsistent success status

The JSON schema permits any lowercase `status`. The service forward gate checks
truth flags but does not require `status` to be `success` or
`success_with_warnings`, nor does it require warning presence to agree with that
status. A schema-valid response with status `failed_numerics` and success truth,
or `success_with_warnings` with an empty warning list, passes installation.

Required action: freeze the two valid forward success statuses and enforce
status/warning consistency before installing artifacts; add mutation tests.

### MODE-F005 — Minor — Protected-envelope drawing duplicates service constants

Client validation uses the capability envelope, but the input preview draws
hard-coded `0.82/1.18/+/-0.18` bounds. A future compatible capability change
would validate one region and draw another.

Required action: pass the parsed capability envelope into the preview and test
that its SVG geometry follows the published values.

## Review verdict

The one-Kernel boundary and frozen scientific conventions remain intact, and
the main geometry/R-Z implementation is sound. The four Major findings block
acceptance because warning truth, downloaded evidence, malformed-input behavior,
and installed-response state can currently be misrepresented. Proceed to a
separate repair commit with regression tests, then re-run all gates.

## Re-review of `2209abe`

The repair diff was re-reviewed against each required action. Warning truth is
now warning-dominant without revoking equilibrium status; downloaded bytes are
descriptor-verified before a Blob exists; malformed JSON roots reach a bounded
contract error; the service rejects inconsistent forward success statuses; and
the preview draws the capability envelope. Mutation regressions cover each
path, the complete browser matrix passes without rewriting snapshots, and the
complete Python repository reports 589 passed with one pre-existing documented
FreeGS environment skip. No Critical, Major, Minor, or Nit finding remains open.
