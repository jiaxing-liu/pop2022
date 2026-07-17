# OFL-UI-003 — detached adversarial review

## Review identity

- Mode: detached, read-only implementation review.
- Reviewed implementation: `b90db9a`.
- Review worktree: `/tmp/ofl-ui-003-review-b90db9a`.
- Base: `db5e5d53530f9b7dd0c7ab6341eae2ececeec31f`.
- Reviewer role: scientific-contract, capability-parity, artifact, localization,
  responsive-interface and single-Kernel adversary.
- Frozen boundary: no original source, accepted reference output, COCOS/sign/
  normalization/`2*pi` convention or canonical gfile was editable.

The detached tree remained unmodified while the reviewer reconstructed the
published service contract, traced every Kernel response field to the browser,
replayed real symmetric/asymmetric solves, inspected physical-scale artifacts,
and attacked localization and single-Kernel invariants.

## Initial verdict

**CHANGES_REQUIRED** — six Major findings are open. The reviewed
implementation correctly adds bilingual canonical routes, strict physical-scale
requests, target-current scale derivation in the Python Kernel, qualified
matching controls and extensive forward/response diagnostics. It nevertheless
overstates complete parity in several places and publishes one numerically
unqualified lower bound for mirrored presets.

## Attack coverage

1. Traced compact target requests through service reconstruction, Kernel schema,
   resolved physical config, signed artifacts and localized browser rendering.
2. Ran target-current Mode B against the real Kernel and checked that `B_ref` is
   derived from integrated normalized current without overriding `CURRENT`.
3. Compared the complete response-Jacobian contract with every rendered table,
   metric and local CSV column.
4. Compared all immutable case grids, quadrature settings and solver thresholds
   with the advanced numerical disclosure promised by the task specification.
5. Attacked matching lower bounds with real `M=N` and `M>N` solves. Symmetric
   `M=7,N=7` was rank four and failed; symmetric `M=14,N=7` was full rank and
   succeeded; asymmetric `M=N=14` used the qualified direct solve and succeeded.
6. Opened generated coil-current artifacts under a physical export and compared
   normalized/SI values with the Kernel response.
7. Audited every English/Chinese message key, URL locale behavior, request/file
   invariance, responsive snapshots, browser scientific imports and lazy/eager
   bundle budgets.
8. Rechecked original-source checksums and the canonical gfile identity outside
   the detached tree.

## Findings

### OFL-UI-003-F001 — Major — custom physical scales are still described as demonstration scales

`service/design.py` publishes a limitation saying the SI scale is a
“demonstration” scale, and `solver/kernel/backend.py` adds the same warning after
every target GEQDSK build. That statement becomes false when a user submits Mode
A values or Mode B derives a field from a signed target current.

Required repair: describe the scale as explicit user-submitted/Kernel-derived SI
metadata, retain the fixed-boundary/experimental limitation, and regress custom
exports so no demonstration-only claim leaks into warnings or capabilities.

### OFL-UI-003-F002 — Major — only part of the qualified response Jacobian is exposed

The Kernel returns implicit and finite-difference matrices, Richardson error,
analytic masks, finite-difference steps, per-group trust radii, agreement/error
maxima, warnings and errors. The browser and CSV expose only the finite-difference
matrix plus two maxima.

Required repair: render all qualified matrices/vectors/diagnostics, distinguish
analytic from finite-difference rows, and export a complete local CSV with
observable/group/method/error/step/trust-radius columns. Add unit and browser
regressions.

### OFL-UI-003-F003 — Major — frozen numerical configuration is not disclosed

The forward response reports selected shapes/counts but omits the immutable
contour/integration/output-grid bounds, quadrature/chunking and coefficient/PF/
geometry warning/failure thresholds promised by the advanced read-only contract.

Required repair: add a strict nested `frozen_configuration` to the Kernel
response, generated contracts and browser diagnostics. It must remain read-only
and be covered by schema and browser tests.

### OFL-UI-003-F004 — Major — mirrored presets advertise a rank-deficient matching minimum

The capability currently accepts `matching_point_count=N_groups` for every
preset. A real symmetric baseline at `M=N=7` produced rank four and condition
number about `1.97e16`; `M=14,N=7` produced full rank with the qualified SVD
least-squares path. The independent asymmetric preset succeeded at `M=N=14`
with the direct solve.

Required repair: publish a per-preset minimum: `2*N_groups` for mirrored presets
and `N_groups` for independent presets. Enforce it in the service and browser,
preserve asymmetric direct solving, update the scientific copy, and add service/
browser plus real-solver regressions.

### OFL-UI-003-F005 — Major — physical coil-current CSV leaves SI current blank

`forward/coil_currents.csv` contains `current_a_if_scaled` but the forward output
writer receives no physical scale, so target GEQDSK bundles leave the column
blank even though the response contains `pf_currents_a`.

Required repair: pass the resolved physical scale only for physical exports,
populate amperes through the central unit conversion, retain blank values for
unscaled forward runs, and compare the CSV with the Mode B response in a real
Kernel regression.

### OFL-UI-003-F006 — withdrawn — duplicate-entry suspicion was not reproducible

An early minified-source scan appeared to show duplicate current-note and
mapping entries. Exact line-level inspection of the immutable reviewed ref found
one current note, one `BCENTR_t` field and distinct `psi_hat` fields in separate
structures. The suspicion is withdrawn rather than converted into a code change.

### OFL-UI-003-F007 — Major — Kernel 1.1.0 had no versioned scientific golden corpus

The implementation advances `KERNEL_VERSION` from 1.0.0 to 1.1.0, but the
accepted `reference/expected_outputs/kernel_v1/` corpus remains explicitly
frozen at 1.0.0. The complete Python replay therefore failed the live golden
comparison. Updating those accepted files in place would violate this task's
frozen-reference boundary even if only version metadata changed.

Required repair: preserve the accepted 1.0.0 corpus byte-for-byte, create an
additive Kernel-1.1.0 corpus, point the current generator/live tests at it, and
prove that corresponding semantic projections differ only in
`kernel_version`.

### OFL-UI-003-F008 — Minor — live qualification assumed pre-i18n canonical URLs and a globally unique export note

The first production Chromium replay reached the deployed UI and Kernel, but
two test assertions still expected `/` and `/explorer` rather than their
canonical `/en` routes, and one unscoped text locator matched more than one
truthful `production_ready=false` disclosure. No product, artifact or science
assertion failed.

Required repair: assert the canonical localized routes and scope the export
truth assertion to its export-note region. Replay the complete production
journey after Pages rollback and restoration rather than converting either
failure into a skip.

## Checks that passed

- Mode B derived a positive field and reproduced the signed target current
  without a `CURRENT` override.
- Strict target request/result/preset/artifact identity binding was preserved.
- English and Chinese catalogs had equal key sets and locale changes did not
  change scientific payloads or files.
- No browser scientific implementation, editable COCOS/sign/`2*pi` control or
  unqualified regularization algorithm was added.
- The single-Kernel architecture guard and mutation tests passed.
- Initial web unit/build checks and the 52-test Chromium matrix passed; a final
  replay is required after repairs.
- Original checksums passed and the canonical gfile remained
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Repair gate

F001–F005 and F007 must be resolved with independent regressions. A fresh detached worktree at the repair commit must
replay the targeted attacks, full Python/Web/Playwright suites, architecture and
secret checks, original checksums and canonical gfile hash before acceptance.

## Repair re-review

Repair commit `ec04e0b5625af5ef74735fff271890b5022f63ec` was reconstructed in
fresh detached worktree `/tmp/ofl-ui-003-rereview-ec04e0b`. The original
attacks and new browser-client/golden-version mutations were replayed. All 16
targeted real-Kernel tests passed, generated contracts were exact, the
single-Kernel guard passed, every old/new golden pair differed only by
`kernel_version`, and the tree remained clean. Full source-bearing checks ran in
the main worktree because original POP directories and the canonical generated
gfile are deliberately untracked and therefore absent from detached worktrees.

The first live Chromium qualification then identified Minor F008 in the remote
test contract. Commit `7cbf21f81656b719fe10d9b12cd9ff369f2aae16`
aligned only those URL/locator assertions. After a production Pages rollback
to the accepted predecessor and restoration of the exact new bundle, all 44
served assets matched their frozen hashes and the complete production browser
journey passed four applicable tests in 269.21 seconds. The journey exercised
English and Chinese public routes, login, exact response/download, the
independent asymmetric target, no-export behavior, Mode A, Mode B, SI coil
currents, both gfiles, accessibility and reflow.

**Final verdict: PASS.** F001–F005, F007 and F008 are resolved. F006 remains
withdrawn. No open Critical, Major or Minor finding remains.
