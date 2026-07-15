# Current handoff

## Current milestone

M3 PF-current response physics specification is complete after detached review,
repair of six Major and one Minor finding, and detached focused re-review. M4
`frozen_source_preview` is the active successor under the owner's continuous
authorization through M15.

## Branch and accepted refs

- Current M3 branch: `codex/pf-response-spec-m3`.
- M3 implementation: `8782474e6fa9e5231371a319333348bda6bc2e6b`.
- M3 complete fix: `2c459b2b1657469956bcade93edf40fc379105b9`.
- M3 accepted content ref: `f602770237833771725a8d4c98f4bb6aa4d844ca`.
- Forward oracle tag: `forward-oracle-scientifically-qualified`.
- Frozen Stage 2.5/external tags remain unchanged.

## Completed

- Stage 1/2/2.5, external GEQDSK/COCOS validation, delivery workflow, and M2
  independent scientific qualification remain frozen.
- M3 separates `frozen_source_preview` (`is_equilibrium=false`, no GEQDSK) from
  `solovev_free_boundary_fixed_ip_paxis`.
- Exact closure preserves analytic-axis pressure and an independently converged
  continuum analytic-anchor plasma current; the legacy `100x100` current is only
  provenance.
- M5 must construct and bridge-qualify `free_boundary_anchor`; the old finite PF
  matching result is not assumed to be an exact fixed point.
- Preview Taylor truncation and exact model-form error are separate; the latter
  is generally first order.
- The public exact current domain is empty until M6 emits
  `supported_current_domain.json`; no clipping is allowed.
- Physical PDE/Green boundary residuals, topology/failure states, current scale,
  positive-span branch, and exact GEQDSK requalification are frozen.

## Tests

```text
python -m pytest tests/workflow/test_m3_physics_spec.py -q
13 passed in 0.04 s

MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
267 passed in 56.85 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

Canonical g-file SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## M3 adversarial findings

- F001 Major resolved: continuum `Ip`, not legacy grid current.
- F002 Major resolved: no false preview/exact first-order equality.
- F003 Major resolved: explicit forward-to-exact anchor bridge.
- F004 Major resolved: empty pre-M6 public exact domain and machine range artifact.
- F005 Major resolved: separate exact GEQDSK/CURRENT/Q/COCOS/PSIRZ gate.
- F006 Major resolved: reproducible PDE and physical Green-boundary residuals.
- F007 Minor resolved: PF current normalization and v1 span orientation.

## Known limitations

- Exact-X Q remains a last-strictly-interior hold; it is not evaluated at the
  singular separatrix.
- M3 contains no changed-current implementation. The continuum current target is
  intentionally unresolved until M5's two independent convergent paths pass.
- No public exact PF-current range or exact changed-current GEQDSK exists before
  M6 qualification.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, or `2*pi` without an
  accepted migration.
- Preview/equilibrium truth labels, the exact anchor bridge, or no-clipping rule.
- Secret values or failed/stale results to satisfy a gate.

## Next action

Create M4 on a dedicated branch. Implement only PF group vacuum-flux
superposition, tracked critical points/contours, implicit shape derivatives,
central-difference oracle, topology/conditioning margins, and atomic failure
objects. Every result remains `model=frozen_source_preview`,
`is_equilibrium=false`, and `geqdsk_export_allowed=false`. Do not begin M5 until
M4 passes its own adversarial review.
