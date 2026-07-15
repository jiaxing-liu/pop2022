# OFL-RSP-003 — acceptance

## Decision

PASS. M4 satisfies its deliberately non-equilibrium frozen-source preview
contract with zero open Critical/Major finding and no accepted limitation.
Model boundaries are explicit scope, not suppressed defects.

## Accepted reference

`697362ce73b723f7660649ff9f82f2e6a5ec98d5`

## Acceptance evidence

- Immutable implementation `665b49e8` received a detached read-only attack.
- Five Major and three Minor findings were reproduced with numerical/source
  evidence rather than inferred from existing passing tests.
- Fix `11e645b0` resolves F001–F008 with one or more regressions each.
- Detached focused re-review at the exact fix ref reports `22 passed` and all
  eight independent fix assertions true.
- Full suite: `289 passed in 97.06s`.
- Original checksum manifest passes and canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Frozen M4 decisions

- The model ID is `frozen_source_preview`; `is_equilibrium` and GEQDSK export
  remain false in every success/failure artifact.
- PF changes are exact vacuum-field superposition on an immutable plasma/source
  anchor; no Grad-Shafranov plasma re-equilibration is implied.
- Anchor identity binds source/configuration/critical/curve/grid/current content.
- Axis/X topology and limiting-saddle order are explicit success gates.
- Analytic derivatives require an independently converged complete nonlinear
  finite-difference oracle; area/perimeter are FD-only.
- Linear trust requires all ellipsoidal, combined-flux, and critical-motion
  components to pass; values are never clipped.
- Failures atomically replace only owned output and never retain old fields.

## Successor

M5 is active and must first construct a bridge-qualified exact free-boundary
anchor under the M3 closure. M4 does not authorize a public exact current range,
changed-current GEQDSK, browser work, or deployment.
