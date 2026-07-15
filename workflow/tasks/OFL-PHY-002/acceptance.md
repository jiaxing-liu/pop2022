# OFL-PHY-002 — acceptance

## Decision

PASS. M3 is a specification-only milestone with zero open Critical/Major finding
and no accepted limitation. Known future work is represented as an explicit
prequalification state, not a successful solver claim.

## Accepted reference

`f602770237833771725a8d4c98f4bb6aa4d844ca`

## Acceptance evidence

- Detached review of immutable implementation ref found F001–F007.
- Fix `2c459b2b1657469956bcade93edf40fc379105b9` resolves all seven with executable
  regressions.
- Detached focused re-review at the exact fix ref passed all finding assertions.
- M3 tests: `13 passed in 0.04s`.
- Full suite: `267 passed in 56.85s`.
- Original checksum manifest passed; canonical g-file remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Frozen M3 decisions

- Preview and exact equilibrium are different model IDs and truth claims.
- Exact v1 closure preserves converged continuum analytic-anchor `I_p` and
  analytic-axis pressure on the qualified positive-span COCOS-3 branch.
- The finite PF-matched state bridges to, but is not assumed equal to, the exact
  free-boundary anchor.
- Preview Taylor error is separate from generally first-order exact model-form
  error.
- Public exact domain is empty before M6; M6 must publish tested bounds and never
  clip.
- Exact GEQDSK export requires its own complete M6 qualification.

## Successor

M4 is activated automatically and is limited to the non-equilibrium
`frozen_source_preview` implementation and qualification.
