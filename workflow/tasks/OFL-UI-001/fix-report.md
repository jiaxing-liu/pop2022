# OFL-UI-001 — fix and re-review

## Repair identity

- Primary repair commit: `06b090b59fcafd3b218b16b3a170f0734113eb92`.
- Final repair ref after re-review hardening:
  `2857438c4a7b9c4f26036997bff5353846e53f45`.
- Reviewed implementation: `260ab2fc7fcb1371f8a275cc5403c7efb4abdd11`.
- Scope: M10 design source, deterministic display fixtures, regressions and
  evidence only.  No API, production application, browser Kernel, scientific
  computation or deployment code was added.

## Finding disposition

| Finding | Repair | Regression | Status |
|---|---|---|---|
| F001 Major | Generated fixed display samples from accepted grid/LCFS/matching artifacts with recorded SHA-256 provenance; used one explicit linear R/Z mapping; replaced invented coil positions with a labelled seven-item polarity key. | Source-hash and selected-CSV-row copies, mapped axis/X/LCFS coordinates, and exact polarity list are asserted. | resolved |
| F002 Major | Split attempted-event notices from retained prior-result diagnostics; added concrete warning code, margin, gate and action. | Non-convergence provenance and `domain_margin_small` detail are asserted. | resolved |
| F003 Major | Limited the disabled first-release reference selector to the sole Kernel-v1-qualified `symmetric_baseline`. | UI value/options are cross-checked with `solver/kernel/backend.py`. | resolved |
| F004 Major | Added visible loading, `<noscript>` recovery, fixture-load failure, focus transfer and reload guidance. | Browser JavaScript disable and aborted plot-fixture request attacks are asserted. | resolved |
| F005 Minor | Added a named 44-pixel keyboard copy action and live confirmation for the full result ID. | Clipboard mock asserts the untruncated immutable identity. | resolved |

## Repair verification

- `npm --prefix design run validate`: 20 passed in 32.8 s.
- `npm --prefix design run capture`, twice: all 18 PNGs plus the manifest were
  byte-identical; aggregate digest
  `28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c`.
- `MPLCONFIGDIR=/tmp/openfusionlab-matplotlib .../.venv/bin/python3
  design/scripts/build-plot-fixture.py --check`: passed.
- `python3 scripts/check_single_kernel_architecture.py`: passed; one Python
  Kernel remains the only scientific implementation and browser rewrite is
  false.
- `sha256sum -c --quiet reference/original_checksums.sha256`: passed.
- Canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Isolated re-review

- Final mode/ref: detached HEAD at
  `2857438c4a7b9c4f26036997bff5353846e53f45` in a fresh `/tmp` worktree.
- Environment-only inputs: project-local locked `node_modules` and Chromium
  links plus the ignored accepted matching-surface CSV.  The latter was linked
  only after its SHA-256 matched the fixture value
  `632a6da85feaa40484425c709a752a1013cd2a165134729e810ca044754ae168`.
- The first repair re-review found that rendered polarity and its assertion
  shared the fixture `polarity` label.  F001 therefore stayed open until the UI
  derived polarity directly from the accepted signed `current_hat`, and the
  test independently checked the duplicate label against that sign.
- Fault injection changed PF1's label from negative to positive while keeping
  its accepted negative current.  The focused test failed with the exact
  positive/negative mismatch; the mutation was then reversed with no tracked
  diff.
- `npm --prefix design run validate`: 20 passed in 32.6 s after restoration.
- Plot-fixture check, single-Kernel architecture check and the frozen screenshot
  aggregate digest all passed in the detached tree.
- All five original attacks were replayed through executable assertions;
  no Critical, Major or Minor finding remains open.
- Dependency/fixture links were removed; `git status --short --branch` showed
  only detached HEAD and `git diff --exit-code` returned zero.

Re-review verdict: **READY_FOR_ACCEPTANCE**.
