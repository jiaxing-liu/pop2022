# Current handoff

## Current milestone

M6 local nonlinear-current-domain and exact changed-current GEQDSK qualification
is accepted after detached adversarial review, repair and re-review.  The active
successor is M7: specified local PF-current response followed by nonlinear
continuation, under the same implementation → adversarial review → repair gate.

## Branch and refs

- Current branch: `codex/nonlinear-qualification-m6`.
- M5 initial implementation: `84899bce81b83f969558c0ce6aad1c69a7e1ecd1`.
- M5 product repair: `9889904484f76b15addac942eeecc09caefaf3e0`.
- M5 accepted content: `d27e92a242374ef4b9aceed014990586dc6f9de1`.
- Exact anchor ID: `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
- M6 passed report SHA-256: `9ad147e81afbf1f0f994812791c5590750befd577a6458d310adeb9c09eecea2`.
- M6 local-only certificate: `6ce4ab281b86e8c78551740c71809765434d313a3e655e2dd9c78fa81a3b1ce8`.
- M6 exact-export certificate: `de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e`.
- M3 tag: `pf-response-model-specified`.
- Forward oracle tag: `forward-oracle-scientifically-qualified`.
- Frozen Stage 2.5/external tags and canonical artifacts remain unchanged.

## Completed

- Stage 1/2/2.5, external GEQDSK/COCOS validation, workflow, M2 independent
  qualification, and M3 response-model specification remain frozen.
- `solver.free_boundary` constructs the content-addressed exact fixed-`Ip`/
  fixed-`p_axis` anchor and continues prescribed PF group currents with exact
  completion, rollback and named topology/numerical failures.
- The non-square sparse `Delta*` solve uses a conservative nodal source,
  free-space Green boundary, independent Carlson physical oracle, cut-cell
  moments and independent boundary-current moment.
- Whole-grid axis/saddle search, Hessian classification, limiting-saddle branch,
  axis-connected LCFS rays, LCFS/support/profile/anisotropic-domain gates and
  bridge checks are mandatory for success.
- Atomic JSON/CSV/NPZ/PNG output binds solver/Git/request/content provenance and
  cannot publish success without matching invariant and bridge evidence.
- The five predeclared positive/negative/combined/refined/return paths all pass;
  refined paths truly cap every attempt at `1/16`.
- M6 adds a no-clipping radius-0.02 current ellipsoid, 18 endpoint paths,
  worst-path checks, bicubic grid/box scans, stable failure mutations, FreeGS
  comparison and exact changed-current GEQDSK validation.
- FreeQDSK 0.5.2 and eqdsk 0.8.0 read/write the actual nonzero endpoint,
  identify the frozen convention as COCOS 3, and preserve R-fastest PSIRZ.
- Production exact GEQDSK export requires byte-hash-bound M6 and two-reader
  evidence; F010's former boolean-only authorization bypass is regression-tested.

## Tests

```text
python -m pytest tests/free_boundary -q
36 passed in 165.76 s

python -m pytest -q
325 passed in 262.08 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

Canonical g-file SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## M5 adversarial findings

- F001/F002 resolved: actual nodal current and independent Carlson/boundary-
  moment truths replace algebraic/shared-oracle checks.
- F003 resolved: refined and recovery paths enforce a true per-run `1/16` cap.
- F004 Critical resolved: complete physical content, lineage, bridge and exact
  completion identities cannot be forged.
- F005/F006 resolved: success evidence and strict failure serialization are
  mandatory; physical profiles are explicit inputs.
- F007–F009 resolved: anisotropic margin, named failure mutation matrix and
  component-wise symmetry enforcement match the specification.

## Known limitations

- Exact-X GEQDSK Q remains a last-strictly-interior hold.
- M4 remains deliberately non-equilibrium; M5 is an equilibrium but remains
  `experimental_unqualified` outside its exact anchor/small evidence paths.
- M6 is qualified only for its frozen 129 by 131 configuration/radius-0.02 domain
  and tested grid envelope.  The 257 by 261 solve remains unsupported.
- Asymmetric/non-unit-triangularity bridge cases remain explicitly unsupported;
  they must not be selected or advertised as equilibrated branches.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, or `2*pi` without an
  accepted migration.
- Preview/equilibrium truth labels, exact-anchor bridge, or no-clipping rule.
- Secret values or failed/stale results to satisfy a gate.

## Next action

Start M7 from the accepted M6 certificate.  First freeze a mathematical
specification for local response and continuation topology/failure semantics;
then implement independent finite-difference and nonlinear continuation checks.
Do not expand the current domain, change COCOS/sign/2π, or enter browser work
until the M7 adversarial review is accepted.

## Pre-browser workload gate

M7 has frozen a transport-neutral response specification and measured the
accepted 129 by 131 scientific workload in
`docs/COMPUTE_BUDGET.md` / `reference/expected_outputs/m7_compute_budget.json`.
Native reference timings are 71 ms per prepared frozen-source preview, 8.05 s
for an exact anchor, and 106.51 s for one certified nonzero exact continuation,
with process peak RSS 344 MiB.  Before M8 browser-core work, obtain owner choice
between hybrid (recommended: static UI/local preview + server exact jobs),
server exact, or explicitly preview-only static release.
