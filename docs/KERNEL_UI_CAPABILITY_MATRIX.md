# Kernel-to-UI capability matrix

Status: frozen for `OFL-UI-003`. The rule is capability parity, not indiscriminate parameter exposure.

| Area | Implemented source | Current UI before OFL-UI-003 | Product disposition | Reason/evidence |
|---|---|---|---|---|
| Four forward target presets | `reference/inputs/*.json`, `service/design.py` | exposed | editable | tracked paper/reference inputs |
| Source `a_hat`, `b_hat` | forward case | exposed | editable, bounded | existing target contract |
| Axis, X points, midplane constraints | forward case | exposed | editable, bounded | model-defining target inputs |
| PF filament positions and symmetry coupling | forward case | exposed | editable, bounded | existing protected-envelope validation |
| Matching point count | `geometry.matching_point_count`, SVD/direct PF solver | hidden | bounded expert control | default 100/140; mirrored minimum `2*N_groups`, independent minimum `N_groups`, maximum 200 |
| Matching `eta` | `geometry.matching_eta` | hidden | bounded expert control | validated discrete range `1e-6` through `1e-2` |
| Matching point distribution | `arclength_full` | hidden | read-only | only qualified implementation |
| Direct vs least-squares method | `pf_current_solver.py` | hidden | derived read-only | selected from M=N or M>N, not a user algorithm switch |
| Matrix MxN, rank, condition, singular values | PF solution | partly shown | display | necessary to understand conditioning |
| Fit max/RMS/relative residual and dense hold-out | PF validation | partly shown | display | independent fit-quality evidence |
| Current vector norm | PF solution | hidden | display | exposes amplification without inventing regularization |
| Coefficient matrix/rank/condition/residual/agreement | coefficient solver | hidden | display in advanced diagnostics | already computed; helps detect bad shape constraints |
| LCFS/matching area/perimeter, midplane/top/bottom geometry | geometry modules | hidden | display | already derived, user-relevant shape evidence |
| Plasma current/source, flux statistics and stage times | forward result | hidden | display | performance/physics provenance |
| Plasma, coil and total 2-D flux | Kernel response/artifacts | plotted total only | plot selector + artifacts | decomposition already computed |
| Contour/ray grids and counts | forward case | hidden | read-only disclosure | validated defaults; not casual product knobs |
| Integration grid/quadrature/Green epsilon | forward case | hidden | read-only disclosure | sensitive implementation controls |
| Solver warning/failure thresholds | forward case | hidden | read-only disclosure | changing them alters success semantics |
| GEQDSK R0 and B reference | physical config | one fixed demo | editable via scale mode A | explicit physical scale |
| Target signed plasma current scale | unit conversion plus integrated `Ip_hat` | absent | editable via scale mode B | derives positive B reference; never overrides CURRENT |
| RCENTR/BCENTR | physical config | hidden fixed | editable, bounded, coupled to frozen toroidal sign | standard explicit GEQDSK reference data |
| Pressure reference/value/policy | profiles | hidden fixed | advanced editable | a,b fix derivatives, not absolute pressure |
| F reference/value/branch | profiles | hidden fixed | advanced editable except frozen branch sign | b fixes derivative, not absolute F |
| GEQDSK grid bounds/NW/NH | physical config | hidden fixed | advanced editable in normalized coordinates | explicit physical output grid; non-square supported |
| Limiter | physical config | hidden none | advanced optional user points | no fake rectangular limiter |
| COCOS, psi/2pi/current/toroidal signs | Kernel conventions | displayed in footer | frozen read-only | accepted physics baseline |
| Q-profile integration/validation settings | physical config | hidden fixed | read-only | validated numerical method, not a UI tuning surface |
| Resolved scales/config/hash/current/profiles/Q status | GEQDSK build | artifact-only | display after solve | removes hidden defaults and supports reuse |
| Preview observables | Kernel preview | mostly hidden | display | axis/X/midplanes/elongation/triangularity/area/perimeter |
| Preview trust, candidates, Hessian and held-out diagnostics | Kernel preview | mostly hidden | display in advanced diagnostics | explains preview validity/failure |
| Optional response Jacobian | Kernel preview | request hardcoded false | opt-in expert capability + complete CSV | exposes implicit/finite-difference matrices, Richardson error, analytic mask, steps, trust radii and all validation maxima |
| Exact observables/PDE/Green/cache/current diagnostics | Kernel exact | partly shown | display | qualified result evidence |
| Exact GEQDSK | Kernel exact_geqdsk | exposed | unchanged | certificate-bound production-ready path |
| Artifact download/import/local history | browser/service | exposed | retained and localized | already validated data workflow |
| Green epsilon, arbitrary grids, arbitrary tolerances | Kernel internals | hidden | not editable | prevents unqualified numerical variants |
| Weighted LS/Tikhonov/normal equations | not implemented/qualified | absent | not exposed | no false feature |
| Browser Python/TS/WASM solver | deliberately absent | absent | not exposed | one maintainable Python Kernel |

## Numerical interpretation shown in the product

An overdetermined fit samples the matching surface more densely and usually reduces sensitivity to where individual points land. It does not remove near-linear dependence between coil response columns. Full-surface mirrored sampling at `M=N_groups` is specifically excluded after a real rank-deficiency reproduction; the independent asymmetric `M=N` direct path remains qualified. Therefore the interface reports point count, method, singular values, rank, condition number, fit residuals, independent dense-surface error and current norm together, and never labels a high-point solve “well-conditioned” solely because `M>N`.

## UI invariants

- Every editable quantity has a unit, range, default source and validation message.
- Every frozen quantity that materially affects interpretation is visible in a read-only conventions/numerics summary.
- A failed or stale result never reuses current-input geometry as though it succeeded.
- Locale changes labels and formatting only; request bodies, hashes and artifacts are invariant.
