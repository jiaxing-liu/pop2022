# OFL-FB-006 — adversarial-finding repair report

## Repair scope

This repair changes only M7 response evidence, validation, and workload
measurement.  It does not change the M5/M6 equilibrium equations, frozen COCOS
3 signs, normalization, supported current ellipsoid, canonical forward gfile,
or any original POP source.

## Findings and repairs

| Finding | Repair | Independent regression |
|---|---|---|
| `M7-F001` | The benchmark now constructs the preview from the accepted exact M6 state, records dependency versions, and measures evidence-bound exact GEQDSK build and write separately. | `tests/workflow/test_m7_compute_budget.py` checks anchor kind/state identity, truth flags, GEQDSK state/hash/readiness and dependency evidence. |
| `M7-F002` | Every nonzero `+h`, `-h`, `+h/2`, `-h/2` endpoint now compares frozen-source preview and exact equilibrium at byte-identical current vectors and stores `model_form_difference = preview - exact`. | Artifact tests recompute every named difference and require non-equilibrium / GEQDSK-forbidden preview flags. |
| `M7-F003` | Trust-only `reclassify_existing` was removed. Qualification performs all four nonlinear solves, stores endpoint observables, reconstructs both derivative matrices, and can require a full replay against an earlier artifact. Successful table metadata, identifiers, and derived matrices are validated. | Artifact tests derive both response matrices only from endpoint observables; forged success metadata fails; replay records require recomputed endpoint states and exact derivative/ID agreement. |
| `M7-F004` | Exact preview anchor identity now hashes the certificate, state/case/input identities, grids, all field components, coils/groups, baseline currents, topology seeds, limiting X point and LCFS. | Current, LCFS, certificate and input mutations retaining the old ID all fail construction. |
| `M7-F005` | A frozen strict ceiling requires every scaled h/h2 difference to be below `0.05`; equality or exceedance fails with no response matrices. | A dimensionally material synthetic h/h2 inconsistency is rejected, and artifact tests enforce the ceiling. |

## Scientific meaning

The 5% value is a qualification ceiling, not a formal convergence-order claim.
The preview/exact difference is a model-form difference between a frozen plasma
source and a re-equilibrated fixed-Ip/fixed-paxis state; it is never an
equilibrium residual and cannot authorize GEQDSK export.

## Commits and evidence

- Reviewed implementation: `f6f6d4a4e2e294ac3f0a1f101ce438b324a84547`.
- Review record: `3678f55`.
- Core repair and regression tests: `67d114d`, with the standalone tampered
  replay attack frozen at `50e7aa8`.
- Recomputed endpoint artifacts and exact workload benchmark: `6bb723d`.

## Verification

Final targeted/full-suite results, artifact hashes, raw-source checksums and the
canonical gfile hash are recorded after the completed replay in the acceptance
record.  No finding is marked resolved until detached re-review reproduces the
original attack and observes failure or independently reconstructs the new
evidence.
