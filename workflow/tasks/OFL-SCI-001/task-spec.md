# OFL-SCI-001 — independent scientific qualification specification

## Goal

Independently attempt to falsify the frozen Stage 1/2/2.5 forward equilibrium,
GEQDSK, COCOS, and Q-profile claims, repair only reproducible defects with
regressions, and freeze a qualified oracle before any changed-PF-current model is
defined.

## Context and baseline

- Base ref: `9cdf38a306e84f6e243fb6b679d77f345c710136` on `main`.
- Frozen artifacts: original POP trees/checksums, four JSON cases, canonical
  symmetric output, canonical g-file SHA-256
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Frozen conventions: COCOS 3; right-handed cylindrical coordinates;
  `psi=R*A_phi=Phi_p/(2*pi)` in Wb/rad; no additional `2*pi`;
  `B_R=-(1/R)dpsi/dZ`, `B_Z=(1/R)dpsi/dR`;
  `-dp/dpsi=a`, `-F*dF/dpsi=b`, and `J_phi=-aR-b/R` in normalized form.
- Source evidence: rendered paper pages plus raw Mathematica, MATLAB, Fortran,
  input, output, contour, convergence, and GEQDSK-format files.
- M2 follows accepted `OFL-PLAN-001` and precedes every response/inverse task.

## Scope

In scope:

- read-only derivation and numerical reconstruction that does not call production
  solver helpers for the quantity under audit;
- analytic basis/operator/derivative and shape-constraint checks;
- LCFS/matching topology, ray/contour, orientation, and polar-error checks;
- Green kernel, elliptic-parameter, plasma quadrature, PF response, rank,
  conditioning, and residual checks;
- four supplied paper cases plus eta, grid, matching-point, regularization, and
  supplied coil-position variants;
- SI, CURRENT, GEQDSK array order, COCOS/sign/`2*pi`, profiles, and q checks;
- mutation tests aimed at common-mode errors and stale-success behavior;
- exact-separatrix Q policy decision and severity-ranked qualification report;
- fixes only when evidence proves an implementation defect without changing an
  unresolved physical convention.

Out of scope:

- changed-PF-current response, inverse LCFS, free-boundary equilibrium, browser,
  Figma, deployment, or any modification of original POP files;
- replacing a frozen convention merely because another convention is common;
- claiming the exact X-point integral is finite or directly evaluated;
- approving from plots without scalar/array/invariant evidence.

## Requirements and constraints

- Render and visually inspect the equation-bearing paper pages; text extraction
  is navigation aid only.
- Keep qualification calculators independent of `solver.reference` and
  `solver.geqdsk` for every audited formula; comparison adapters may load output
  artifacts but may not reuse the implementation under test.
- Use at least two independent paths for every critical convention, and record
  the raw formula/source location and numerical tolerance.
- Add mutations for sign, `k` versus `m=k^2`, R/Z ordering, `2*pi`, rank,
  gauge-offset, topology selection, and stale/non-finite success.
- Use rectangular/asymmetric manufactured grids and at least ten coordinate-wise
  PSIRZ comparisons.
- Separate exact X-point mathematics from the representational choice for the
  final finite GEQDSK Q sample.
- A detached worktree review must inspect the immutable implementation commit;
  same-context approval is prohibited because risk is critical.
- Any unresolved sign, normalization, `2*pi`, COCOS, missing input, or multiple
  physical solution is recorded and blocks the affected result.

## Physics/numerical contract

- Governing definitions: normalized Grad-Shafranov operator
  `Delta*=d2/dR2-(1/R)d/dR+d2/dZ2`; Solov'ev source
  `Delta*psi=a*R^2+b`; axis/X/midplane constraints exactly as frozen.
- Units: normalized calculations remain dimensionless; SI audit uses independent
  dimensional analysis with explicit non-unit `R0` and `B0`.
- Signs/COCOS: audit COCOS 3 and the frozen negative plasma current with positive
  `B0`, `F`, and q; do not convert conventions during comparison.
- `2*pi`: `psi` is Wb/rad; one poloidal-flux/radian convention only.
- Arrays: internal flux arrays are `(NZ, NR)`; GEQDSK serializes R fastest as
  `((psirz(i,j),i=1,nw),j=1,nh)`.
- Success: all critical invariants, independent comparisons, mutation tests,
  baseline checksums, and full regressions pass with zero open critical/major
  findings.
- Failure: non-finite values, rank loss, unexplained condition/residual failure,
  wrong topology, sign/order/scale conflict, stale results, or unsupported exact
  separatrix claim makes qualification fail.
- Independent path A: raw-source analytic/symbolic re-derivation and standalone
  high-precision numerical formulas, without production imports.
- Independent path B: finite differences, ray roots, direct quadrature/field
  identities, manufactured grids, legacy Fortran formulas, and third-party
  GEQDSK semantics as applicable.

## Design contract

Not applicable: this is a scientific qualification task and creates no UI.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Enforce critical-task evidence and detached review gates | repository skill |
| `pdf` | used | Render and visually verify equation-bearing source pages | installed Codex system skill |
| SymPy/NumPy/SciPy | used | Independent symbolic, finite-difference, elliptic, and quadrature checks | project environment |
| FreeQDSK and eqdsk | used | Preserve independent GEQDSK/COCOS evidence | project validation dependencies |
| Jupyter notebook | skipped | A deterministic script/JSON report is easier to test and diff | not required |
| Figma/Opendesign | skipped | No interface artifact is in scope | deferred to M10 |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Independent calculator repeats production algebra | Common-mode false pass | derive from raw source, prohibit production imports, mutation tests |
| Plot resemblance hides topology/ordering error | Wrong LCFS or transposed field | scalar invariants, ray roots, asymmetric coordinate samples |
| X-point q divergence is hidden by finite grid | Misleading GEQDSK profile | asymptotic audit and explicit finite-sample policy/status |
| Raw files are modified during reproduction | Loss of scientific provenance | checksum before/after and write only to tracked qualification paths/tmp |
| Review shares builder assumptions | Critical defect survives | detached immutable worktree review |

## Done when

- [ ] Equation-bearing paper/format pages are rendered and cited by page.
- [ ] Standalone audit code and a machine-readable qualification report exist.
- [ ] Basis/operator/constraints, geometry, kernel/integration/PF matching, units,
  COCOS/`2*pi`, CURRENT/profiles/PSIRZ, and q have independent evidence.
- [ ] Four cases and supplied eta/grid/matching/epsilon/coil-position evidence are
  audited at their supported claim level.
- [ ] Mutation tests demonstrate detection of the named common-mode failures.
- [ ] Exact-X-point Q policy is justified without claiming a finite separatrix
  integral.
- [ ] Detached adversarial review has zero unresolved critical/major findings.
- [ ] Full tests, original checksums, frozen outputs, and g-file hash pass.
- [ ] A reviewed tag freezes the qualified forward oracle; M3 is activated next.

## Decisions needed

None at specification time. Any irreducible convention conflict discovered by
the audit becomes an explicit blocking decision rather than an inferred change.
