# OFL-FB-005 — implementation report

## Implemented outcome

M6 adds an executable local prescribed-current certificate around the frozen M5
canonical symmetric free-boundary anchor, with no clipping.  The certificate is
the radius-0.02 ellipsoid in the accepted M4 group scales and binds the exact
anchor, forward anchor, report SHA and Git commit.  The local-only certificate
is retained, and a separately content-addressed successor permits exact GEQDSK
export only when bound report and external-reader evidence are supplied.

The canonical M6 local-domain report is `passed`, binds exact anchor
`e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`, and
has SHA-256 `9ad147e81afbf1f0f994812791c5590750befd577a6458d310adeb9c09eecea2`.
The local-only certificate has ID
`6ce4ab281b86e8c78551740c71809765434d313a3e655e2dd9c78fa81a3b1ce8`; its
export-enabled successor has ID
`de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e`.

## Traceability

| Requirement | Implementation/artifact | Evidence |
|---|---|---|
| Exact nonclipping current domain | `solver/free_boundary/domain.py`, `continuation.py` | membership is checked before and during every path; outside inputs fail `outside_qualified_current_domain` |
| 18 endpoint + worst-path qualification | `scripts/run_free_boundary_m6_qualification.py` | report contains 18/18 endpoints and refined/repeat/return/waypoint/cross checks, all pass |
| Grid/box/parameter convergence | `grid_compare.py`, runner | bicubic `(Z,R)` common-core transfer, 97/161/193 grids, nested boxes and low/high parameters pass unchanged `2e-3` field gate |
| Unsupported stress configuration | runner/report | 257 by 261 stays `diagnostic_out_of_scope`, `nonlinear_not_converged`; never added to certificate scope |
| Independent current/Green/model checks | existing M5 gates plus `invariants.py` | every accepted M6 state preserves all M5 residual/topology/current/profile gates |
| External maintained solver | `freegs_comparison.py`, isolated `.venv-freegs312` | canonical and nonzero endpoint FreeGS tests pass |
| Exact-state GEQDSK builder | `solver/geqdsk/free_boundary.py` | actual nonlinear state fields/profiles/q/current used; synthetic domain tests plus nonzero validation artifact pass |
| Third-party GEQDSK | `scripts/validate_m6_exact_geqdsk.py` | FreeQDSK/eqdsk direct reads, two write-backs, COCOS 3 and PSIRZ order all pass |
| Export provenance | `finalize_m6_exact_export_domain.py`, production writer | report/commit/anchor/scales/radius and external artifact hashes are mandatory to every production write |

## Key numerical evidence

- 18 axis/coupled endpoints: pass, each at normalized endpoint norm `0.02`.
- Worst direction `coupled_dense_increasing`: fine path, repeat, return,
  waypoint and negative-to-positive cross all pass.
- Nested box field/span differences: `2.3084e-5`, `3.3238e-5`.
- Refined-grid field/span differences: 161 by 163 `5.6444e-4`; 193 by 196
  `9.8383e-4`.
- FreeGS: `2 passed, 7 upstream deprecation warnings in 354.98s` in the pinned
  validation environment.
- Nonzero exact GEQDSK: LCFS relative flux error `2.9837e-11`, independent
  Ampere-current relative error `8.6349e-10`, COCOS 3 identified by eqdsk.

## Deliberate limits

- The qualified numerical configuration is the fixed 129 by 131 production
  grid with the tested local convergence envelope; 257 by 261 is unsupported
  because it does not reach the immutable nonlinear `1e-8` gate.
- The asymmetric and nonunit-triangularity supplied cases are explicit
  unsupported validation anchors; their bridge failures are retained in the
  report and no physical branch is guessed.
- QPSI at the X-point boundary is the documented final strictly interior
  surface hold.  GEQDSK validation is `PASS_WITH_LIMITATIONS` for that reason.
- The local-only certificate is preserved; the export-enabled successor is valid
  only with the bound M6 report and two-reader COCOS-3 validation evidence.

## Review handoff

Detached review at `5eec75f` found F010 (boolean-only export authorization),
which is repaired and re-reviewed in `docs/ADVERSARIAL_REVIEW_M6.md`.  M7 local
response/nonlinear continuation work follows the same specification →
implementation → adversarial review → repair → acceptance workflow.
