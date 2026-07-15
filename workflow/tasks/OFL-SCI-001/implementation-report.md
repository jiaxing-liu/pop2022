# OFL-SCI-001 — implementation report

## Outcome

The frozen Stage 1/2/2.5 oracle now has a standalone scientific-qualification
implementation and machine-readable evidence. It reconstructs critical formulas
and data paths without importing `solver.*`, attacks named common-mode failures,
and retains the exact-X Q limitation instead of converting a finite GEQDSK
endpoint policy into a physics claim.

## Implementation commit

`f5708a4d67fb03b671c3106f2a55db3527ff086d`.

This immutable commit is the only ref submitted to detached review. The later
manifest/report commit records evidence but does not alter the implementation
under review.

## Traceability

| Requirement | Evidence |
|---|---|
| Raw-source analytic reconstruction | `qualification/independent_physics.py` |
| Four case coefficient/constraint checks | report `analytic_model.cases` and qualification tests |
| Independent Green path | direct angular vector-potential quadrature versus elliptic expression |
| Independent plasma current | Green-theorem polygon moments versus source-grid quadrature |
| PF matching and coil variants | four archived cases plus four closer-coil response matrices |
| LCFS/polar/eta evidence | raw `LCFS.dat` formula reconstruction and grid-800 eta rows |
| PSIRZ/units/COCOS/2pi | fixed-width parser, ten asymmetric samples, SI derivation, frozen eqdsk identification |
| Q and exact X | Hessian axis limit, arclength/coarea paths, 0.90--0.999 separatrix approach |
| Fault detection | source sign, stale basis, k/m, rank, gauge, topology, NaN, and array-order mutations |
| Durable interpretation | `docs/SCIENTIFIC_QUALIFICATION.md` and updated physics/limitation records |

## Numerical headline

- all nine homogeneous basis functions have exact zero Grad--Shafranov residual;
- all four constraint systems are full rank; maximum residual is `5.67e-15`;
- elliptic/direct-angular Green difference is `1.35e-15` relative;
- independent/baseline plasma-current quadratures differ by `1.66e-4` relative;
- archived response matrices differ by at most `3.91e-8` relative;
- q arclength/coarea paths differ by at most `1.73e-5` relative;
- q rises from `15.35045` at normalized flux 0.90 to `26.50194` at 0.999;
- all eight named mutation families are detected;
- canonical g-file SHA-256 is unchanged.

## Validation

- Qualification suite: `20 passed in 1.02s`.
- Complete repository suite, including external GEQDSK tests: `248 passed in
  53.79s`.
- Original-source checksum manifest: passed.
- `git diff --check`: passed.
- Canonical g-file SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Review handoff

Review commit `f5708a4d67fb03b671c3106f2a55db3527ff086d` from a detached
worktree. Reconstruct the claim from `task-spec.md`, inspect the standalone
module for production imports or shared formulas, rerun mutations and targeted
numerics, challenge topology/root selection and Q singularity, and verify that
no original or frozen artifact changed.
