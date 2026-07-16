# OFL-QA-001 — detached adversarial review

## Review target and independence

- Immutable implementation/report ref: `a39b5db` (feature code `92df782`).
- Detached worktree: `/tmp/openfusionlab-m13-review-a39b5db`.
- Fresh browser dependency state: `npm ci --ignore-scripts --no-audit
  --no-fund`, 131 exact lockfile packages.
- Reviewer role: shared-oracle, transport-integrity, cross-browser,
  accessibility, visual and performance-evidence adversary.

The review regenerated all eight responses with the Python Kernel in the
detached tree (65.72 s), replayed the baseline parity command, then modified
only copied evidence under `/tmp`. It also reconstructed the acceptance claims
from the specification instead of treating existing green tests as proof.

## Replayed and adversarial evidence

| Check/attack | Detached result |
|---|---|
| live Python corpus regeneration | 8 responses and real bundles generated in 65.72 s |
| baseline Node semantic parity | passed, 858 leaves |
| response/manifest descriptor-set divergence | **escaped**: remove one exact response descriptor, recompute corpus response hash/size, keep signed bundle manifest unchanged; parity still passed 8/8 |
| COCOS and sign mutation code path | inspected: schema const and asymmetric sample projection make these mutations fail |
| R/Z transpose path | inspected: rectangular 131x129 shape/dimension check makes the mutation fail |
| WebKit execution | direct evidence already passes, but release script references a mutable tag instead of the recorded digest |
| accessibility state matrix | exact full axe scan exists; warning, stale, invalid-import and failure are asserted functionally but not scanned by the full A/AA qualification rule |
| authentication matrix | common qualification only proves redirect-to-login; actual challenge/login flow remains Chromium-only |
| Home performance sampling | ten `page.goto` calls reuse one browser context/cache despite the specification's cold-page-context definition |

## Findings

### OFL-QA-001-F001 — Major — resolved

**Live parity does not bind the response artifact descriptor set to the
content-addressed bundle manifest.** The checker authenticates the manifest
bytes and verifies every descriptor still present in the response, but it never
parses the manifest and requires its operation/request/descriptors to equal the
response. Because artifact fields are omitted from the semantic projection, a
response can silently drop an artifact and still pass.

Repair must parse the manifest strictly, compare its identity and complete
descriptor array to the response, and add a mutation regression that proves
removal/reorder/hash/size/path divergence fails.

### OFL-QA-001-F002 — Major — resolved

**The claimed cross-browser/A-AA state matrix is wider than the executable
qualification.** Full axe scans cover public/model/preview/exact only. Warning,
stale, invalid import and explicit failure states named in the specification do
not receive the no-exclusion A/AA scan, and the common authentication journey
does not submit the challenge/login form. Green Chromium legacy tests use only
serious/critical axe filtering and cannot satisfy this claim for Firefox or
WebKit.

Repair must run the actual login flow and full A/AA scan of warning, stale,
invalid-import and failure compositions in every engine, while retaining the
existing functional authority assertions.

### OFL-QA-001-F003 — Major — resolved

**Home performance evidence is warm-context, not the frozen cold-page-context
measurement.** The ten samples navigate the same `page`, so later samples reuse
the same HTTP/browser cache. This can understate public route cost while the
report labels the environment as cold page context.

Repair must create a fresh browser context for each Home sample, capture the
resource graph in those contexts, and keep the existing immutable thresholds.

### OFL-QA-001-F004 — Major — resolved

**The WebKit release gate is version-tagged but not image-digest pinned.** The
report records digest
`sha256:5b8f294aff9041b7191c34a4bab3ac270157a28774d4b0660e9743297b697e48`,
while the executable command uses only
`mcr.microsoft.com/playwright:v1.61.1-noble`. A tag mutation would silently
change the supposedly exact review environment.

Repair must execute the tag plus digest reference and record that exact
reference in the machine summary and documentation.

### OFL-QA-001-F005 — Minor — resolved

The one-command gate writes its machine summary only after all commands pass.
A failed gate leaves scattered tool reports but no top-level failed summary or
failed-step identity. This is diagnosable from console output but weakens
automation handoff.

Repair should always write an atomic summary with `success=false`, failed step,
return code and completed checks before exiting.

## Initial decision

**CHANGES_REQUIRED.** Open Critical: 0; Major: 4; Minor: 1.

No frozen physics, COCOS, sign, normalization, current-domain certificate,
Python algorithm, original source or canonical gfile change was found. Repair
must occur on the feature branch, add regressions/evidence, create a new
immutable commit and replay the descriptor-set attack plus the complete
three-engine matrix before acceptance.

## Detached repair re-review

- Immutable repair ref: `4d130c0`.
- Fresh detached worktree:
  `/tmp/openfusionlab-m13-rereview-4d130c0`; fresh lockfile install again added
  exactly 131 packages.
- Live Kernel corpus regenerated again: 8 entries in 65.70 s; baseline parity
  passed all 858 semantic leaves.
- The original copied descriptor-removal attack now exits nonzero with
  `artifact manifest/response identity or descriptor set`; it cannot obtain a
  green report.
- Browser unit/build passed: 65 tests and 251,570 B raw / 78,969 B gzip eager
  JavaScript.
- Workflow failure-summary plus service replay: 63 passed.
- Immutable detached Chromium/Firefox matrix: 15 passed in 1.1 min, including
  actual login, expanded full A/AA states and cold-context performance.
- Immutable detached WebKit matrix: 7 passed in 38.5 s using the exact
  tag+digest image and read-only repository mount.
- Cold-context measured p95 remained well within the unchanged budgets; heap,
  cancellation, ZIP, import and history gates also passed.

All five findings were replayed and are resolved. No new Critical, Major or
Minor issue was found. Final re-review verdict: **READY_FOR_ACCEPTANCE**.
