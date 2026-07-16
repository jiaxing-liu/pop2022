# OFL-UI-001 — fix and re-review

## Repair identity

- Repair commit: `06b090b59fcafd3b218b16b3a170f0734113eb92`.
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

## Re-review

Pending isolated re-review of the immutable repair commit.
