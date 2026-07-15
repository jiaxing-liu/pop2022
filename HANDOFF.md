# Current handoff

## Current milestone

M5 exact free-boundary anchor and nonlinear continuation is accepted after
detached adversarial review, repair and focused detached re-review. M6 nonlinear
domain/external-solver/exact-GEQDSK qualification is the active successor under
the owner's continuous authorization through M15.

## Branch and refs

- Current branch: `codex/free-boundary-continuation-m5`.
- M5 initial implementation: `84899bce81b83f969558c0ce6aad1c69a7e1ecd1`.
- M5 product repair: `9889904484f76b15addac942eeecc09caefaf3e0`.
- M5 accepted content: `d27e92a242374ef4b9aceed014990586dc6f9de1`.
- Exact anchor ID: `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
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
- A public PF-current domain, multiple-case grid/box qualification, independent
  maintained-solver comparison and exact changed-current GEQDSK remain M6.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, or `2*pi` without an
  accepted migration.
- Preview/equilibrium truth labels, exact-anchor bridge, or no-clipping rule.
- Secret values or failed/stale results to satisfy a gate.

## Next action

Merge/tag accepted M5, then start M6 on a dedicated critical-risk task. Freeze a
machine-readable supported-current domain only after mesh/box/step/topology and
multiple-case scans plus an independent maintained-solver comparison. Exact
changed-current GEQDSK requires a separate SI/profile/CURRENT/Q/COCOS/PSIRZ and
two-reader gate; unsupported requests remain failures and are never clipped.
