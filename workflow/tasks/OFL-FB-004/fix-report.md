# OFL-FB-004 — fix and focused re-review

## Fixed outcome

All one Critical, seven Major and one Minor findings from the detached M5
falsification pass are resolved. The exact state now binds complete physical
content and lineage, the actual PDE source conserves signed current, the
physical Green boundary has an independent Carlson oracle, path refinement is
truly capped, physical profiles are explicit, failures are strict and atomic,
and domain/symmetry gates match the written model.

## Finding resolution

| Finding | Correction | Regression | Status |
|---|---|---|---|
| M5-F001 | conservative cell-to-node source plus actual nodal and independent boundary-moment current gates | rectangular nodal reintegration and exact-anchor current assertions | resolved |
| M5-F002 | independently arranged Carlson `RF/RD` physical Green oracle | 25% common-production-kernel mutation | resolved |
| M5-F003 | per-run maximum continuation step | every refined/recovery attempt `<=1/16`, 16 exact steps | resolved |
| M5-F004 | full content address, immutable decomposition, solver/anchor/parent/bridge/completion identity checks | closure/grid/forward/partial-completion mutations | resolved |
| M5-F005 | success requires bound invariant/bridge; nonfinite failure is finite-safe strict JSON; solver/Git/request provenance included | unbridged/mismatched evidence and NaN request attacks | resolved |
| M5-F006 | mandatory strict `profile` request and constructor arguments | missing/unknown/nonfinite/nonphysical inputs | resolved |
| M5-F007 | each box edge normalized by its own grid spacing | anisotropic 3.95-cell radial-margin attack | resolved |
| M5-F008 | stable named status contract plus representative numerical/serialization mutations | `FAILURE_STATUSES` matrix and no-stale-payload assertions | resolved |
| M5-F009 | plasma and every PF group must independently possess Z symmetry | cancellation attack and even-control case | resolved |

## Fix references

- Product repair: `9889904484f76b15addac942eeecc09caefaf3e0`.
- Frozen repaired implementation/evidence reviewed: `a98141d`.
- Canonical exact-anchor ID:
  `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.

## Focused detached re-review

- Worktree: `/tmp/openfusionlab-m5-rereview-a98141d`.
- Ref: `a98141d`, detached and read-only.
- Command: `PYTHONDONTWRITEBYTECODE=1 ... pytest -p no:cacheprovider
  tests/free_boundary -m 'not slow' -q`.
- Result: `35 passed, 1 deselected in 47.83 s`.
- Re-checked canonical identities, explicit profile, actual/current-moment gates,
  nonlinear/PDE/independent-Green/cache residuals, strict JSON and all refined
  attempt sizes. The detached worktree remained clean.
- Result: every original attack is blocked; no new Critical or Major finding.

## Numerical repair evidence

| Check | Result | Gate |
|---|---:|---:|
| actual nodal PDE current | `-0.001392839233483345` | relative `1e-8` |
| independent boundary-moment current | `-0.001392839240593217` | relative `1e-8` |
| nonlinear relative update | `6.85547e-9` | `1e-8` |
| PDE relative residual | `9.31397e-10` | `1e-8` |
| independent Green-boundary residual | `1.53273e-9` | `1e-8` |
| cache/direct error | `4.77397e-16` | `1e-10` |
| refined and recovery max step | `0.0625` | `0.0625` |

The predeclared five-path matrix succeeds in `750.707 s`. Coarse/refined field
difference is `6.35511e-9` of anchor span; the return-to-anchor field difference
is `8.82860e-9`.

## Remaining model boundaries

- M5 remains dimensionless and `experimental_unqualified`; its exact GEQDSK
  permission and public PF-current domain remain false/empty until M6.
- Only the canonical symmetric positive-span constant-Solov'ev branch and small
  qualification paths are evidence.
- FreeGS/external nonlinear qualification, browser, UI and deployment were not
  started in M5.
