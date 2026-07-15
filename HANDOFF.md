# Current handoff

## Current milestone

M4 frozen-source PF-current response is complete after detached adversarial
review, repair, and detached focused re-review. M5 exact free-boundary anchor and
nonlinear continuation is the active successor under the owner's continuous
authorization through M15.

## Branch and refs

- Current branch: `codex/frozen-source-preview-m4`.
- M4 implementation: `665b49e8d388a001bc11f40df51e0462c2f945c5`.
- M4 reviewed fix: `11e645b0426dda4c4e29d24cb4960f12cfe4896f`.
- M4 accepted content: `697362ce73b723f7660649ff9f82f2e6a5ec98d5`.
- M3 tag: `pf-response-model-specified`.
- Forward oracle tag: `forward-oracle-scientifically-qualified`.
- Frozen Stage 2.5/external tags and canonical artifacts remain unchanged.

## Completed

- Stage 1/2/2.5, external GEQDSK/COCOS validation, workflow, M2 independent
  qualification, and M3 response-model specification remain frozen.
- `solver.response` loads/constructs a content-addressed immutable
  `forward_matched_anchor` and superposes complete signed PF group responses on
  explicit non-square `(NZ,NR)` fields.
- Direct Green held-outs, whole-grid critical scans, Hessian classification,
  tracked axis/X branches, competing-saddle rejection, axis-connected ray roots,
  flux/domain gates, and shape observables are implemented.
- Implicit derivatives are independently checked with adaptive complete nonlinear
  central differences. Finite-difference-only area/perimeter rows must converge
  and are included in linear prediction.
- Trust is the maximum of ellipsoidal, actual combined-flux, and critical-motion
  components. Outside it, only the nonlinear frozen-source result may return,
  with warnings and no linear prediction.
- Atomic library/CLI JSON/CSV/NPZ/PNG outputs carry COCOS/normalization/`2*pi`
  metadata and cannot be exported through GEQDSK.

## Tests

```text
python -m pytest tests/response -q
22 passed in 38.50 s

python -m pytest -q
289 passed in 97.06 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

Canonical g-file SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## M4 adversarial findings

- F001 Major resolved: combined forcing/displacement now participate in trust.
- F002 Major resolved: area/perimeter use converged FD rows, never zero fill.
- F003 Major resolved: LCFS/configuration are bound into anchor content identity.
- F004 Major resolved: adaptive Richardson convergence gates every response row.
- F005 Major resolved: a lower competing saddle is a named branch failure.
- F006 Minor resolved: every bundle repeats COCOS/sign/normalization/`2*pi`.
- F007 Minor resolved: contradictory failed/mismatched Jacobians cannot be written.
- F008 Minor resolved: strict JSON constants and named initialization failures.

## Known limitations

- Exact-X GEQDSK Q remains a last-strictly-interior hold.
- M4 is deliberately not an equilibrium; its trust region is not a qualified
  physical current domain and its geometry may differ from M5 at first order.
- The continuum `I_p` target, bridge-qualified `free_boundary_anchor`, and exact
  changed-current GEQDSK remain unimplemented until M5/M6.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, or `2*pi` without an
  accepted migration.
- Preview/equilibrium truth labels, exact-anchor bridge, or no-clipping rule.
- Secret values or failed/stale results to satisfy a gate.

## Next action

Start M5 on a dedicated branch and new high/critical-risk task manifest. First
converge analytic anchor invariants by two independent paths, then implement the
fixed-boundary manufactured elliptic solver, independently checked free-space
Green boundary, and bridge-gated `free_boundary_anchor` before any nonzero
continuation. Do not expose a public exact current range or exact GEQDSK before
M6 qualification.
