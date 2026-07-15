# OFL-PHY-002 — PF-current response and free-boundary physics specification

## Goal

Freeze a well-posed, testable meaning for “change prescribed PF currents and
compute the new plasma boundary,” while keeping a fast frozen-source preview
visibly distinct from a self-consistent Grad–Shafranov equilibrium.

## Context and baseline

- Base ref: `7e27ad88e799da11c468d26d6c173aeacec97ca8` on `main`.
- Frozen oracle: tag `forward-oracle-scientifically-qualified`; canonical g-file
  SHA-256 `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Frozen conventions: COCOS 3, `psi=R*A_phi=Phi_p/(2*pi)` in Wb/rad, no extra
  `2*pi`, `B_R=-psi_Z/R`, `B_Z=psi_R/R`, `-p'=a`, `-FF'=b`, and
  `J_phi=-aR-b/R`.
- Source evidence: qualified POP paper/source reconstruction plus maintained
  FreeGS documentation, TokaMaker's primary paper, and an adaptive Newton
  free-boundary paper.
- Dependency: accepted M2 (`OFL-SCI-001`). M3 precedes all response, nonlinear,
  browser, and product implementations.

## Scope

In scope:

- define `frozen_source_preview` and `solovev_free_boundary_fixed_ip_paxis` as
  non-overlapping models;
- freeze exact unknowns, constraints, conserved quantities, profile closure,
  boundary conditions, topology/branch rules, continuation, diagnostics, and
  failure states;
- decide between a finite analytic Solov'ev-family update and a discretized
  free-boundary solve;
- define M4 preview and M5 exact-solver implementation boundaries;
- define independent and cross-code validation needed before browser work.

Out of scope:

- implementing either response solver, changing the qualified forward oracle,
  exporting a preview as GEQDSK, browser/UI work, deployment, real-time circuit
  dynamics, conducting-wall evolution, or a general reconstruction system;
- silently choosing fixed profile derivatives, fixed beta, fixed source ratio,
  or a limiter when those are not the declared model;
- changing COCOS, current/field/flux signs, SI normalization, or `2*pi`.

## Requirements and constraints

- A changed-coil superposition with frozen plasma current is never called an
  equilibrium and always carries `is_equilibrium=false` and
  `geqdsk_export_allowed=false`.
- The exact default preserves the independently converged continuum signed
  plasma current of the analytic anchor and its magnetic-axis pressure, with
  zero boundary pressure and fixed boundary `F` reference. The legacy `100x100`
  current is provenance only. The two constant Solov'ev derivatives are
  recomputed from these two global constraints on every nonlinear iterate.
- PF group currents are prescribed inputs, not shape-fit unknowns. Coil geometry,
  multipliers, current units, and signs remain explicit.
- The exact solution is branch-local and reached by continuation from a qualified
  exact free-boundary anchor. The finite PF-matched forward state must first pass
  explicit bridge gates; a direct far jump has no success entitlement.
- The baseline has no limiter. It therefore requires a branch-connected limiting
  saddle; a limited equilibrium requires an explicit limiter input.
- No closed axis-containing core, no limiting saddle, ambiguous branch topology,
  invalid pressure or `F^2`, non-finite state, domain contact, or failed residual
  gate returns a successful or stale result.
- All public result objects include model identity, equilibrium truth flag,
  convergence state, topology state, provenance, and frozen-convention metadata.
- Before M6, the public exact supported domain is empty. M6 must publish
  machine-readable current bounds/trust region; no clipping is allowed.

## Physics/numerical contract

- Governing exact model: solve the normalized axisymmetric free-boundary
  Grad–Shafranov equation for total flux, with prescribed filamentary PF flux,
  plasma source supported only on the axis-connected LCFS interior, and vacuum
  elsewhere.
- Profile closure: `p_axis_hat` and converged continuum signed `I_p_hat` are fixed. For
  `Delta_psi=psi_b-psi_a>0`, `a=p_axis/Delta_psi` and
  `b=(-I_p-a*M_R)/M_1_over_R`, where the moments integrate over the current
  plasma domain. These recover `J_phi=-aR-b/R`; orientation-general formulas use
  the signed flux span.
- Units/normalization: existing normalized variables and
  `I_p=(B_ref*R_ref/mu0)*I_p_hat`; SI metadata remain explicit at boundaries.
- Coordinates/signs/COCOS: frozen COCOS 3 and all Stage 2.5 signs are inherited;
  no convention conversion occurs in an iteration.
- `2*pi`: `psi=Phi_p/(2*pi)` throughout; there is no hidden factor in field,
  Green, current, or GEQDSK paths.
- Arrays: field arrays are `(NZ, NR)` with R varying fastest when serialized;
  every implementation and benchmark includes `NR != NZ`.
- Free boundary: the outer-box plasma-flux Dirichlet value is computed from the
  verified free-space Green integral over the current iterate; analytic coil flux
  is added separately. A zero-box boundary is only a named manufactured test.
- Success: exact-anchor bridge, nonlinear/PDE, free-boundary, `I_p`, `p_axis`, source-support,
  critical-point, LCFS, topology, finite-value, and domain-margin gates all pass;
  result replacement is atomic.
- Failure: a named terminal state is returned with the last attempted diagnostics
  but no old solution masquerading as new output.
- Independent validation A: a manufactured/fixed-boundary discrete GS problem,
  finite-difference residuals, Green-boundary reconstruction, mesh refinement,
  and central finite differences for response derivatives.
- Independent validation B: explicitly convention-mapped comparison with
  FreeGS 0.8.2 and, when practical, TokaMaker/OpenFUSIONToolkit or a published
  free-boundary benchmark; the production module may not call the benchmark
  reader/solver internally.

## Design contract

Not applicable. M3 creates physics and numerical specifications only. Future UI
must nevertheless render the preview/equilibrium distinction and all failure
states defined here.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Enforce specification-first critical review and acceptance gates | repository skill |
| FreeGS | used as benchmark authority | Maintained open-source free-boundary formulation and profile/current constraints | official 0.8.2 documentation |
| TokaMaker/OpenFUSIONToolkit | used as benchmark design evidence | Independent FEM free-boundary implementation and cross-code paper | primary paper; OFT v26.6 release |
| SymPy/NumPy/SciPy | planned | Reference discretization, sparse solves, roots, and independent finite differences | project environment |
| PDF/Jupyter | skipped | No new PDF/notebook artifact is required for this specification | not required |
| Figma/Opendesign/imagegen | skipped | No interface or raster artifact belongs in M3 | deferred to M10 |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Frozen-source contour is mislabeled as equilibrium | Scientifically false product output | Separate schema model and hard export prohibition |
| PF currents alone underdetermine plasma evolution | Multiple physical answers | Default explicitly fixes signed `I_p` and `p_axis`; alternatives require distinct model IDs |
| Finite analytic basis cannot represent coil/free-boundary field | Common-mode but low-residual surrogate | Select discretized free-boundary solver; use analytic solution only as initial/golden case |
| Picard iteration converges to another branch | Plausible wrong LCFS | Continuation, axis/X identity tracking, topology margins, rollback |
| Computational box acts like a conducting wall | Wrong boundary physics | Green-integral free-space boundary plus domain refinement |
| X-point topology becomes ambiguous | Discontinuous or arbitrary result | enumerate/classify candidates, reduce step, then fail explicitly |

## Done when

- [ ] The two response models have non-overlapping equations, truth flags, and
  export permissions.
- [ ] Exact unknowns, `I_p`/`p_axis` closure, profiles, boundary condition,
  topology, continuation, and failure states are frozen with equations.
- [ ] Continuum anchor invariants, exact-anchor bridge gates, supported-domain
  policy, and exact GEQDSK requalification are explicit.
- [ ] A discretized free-boundary architecture is accepted and the finite-basis
  surrogate is explicitly rejected as an exact model.
- [ ] M4/M5/M6 implementation and validation boundaries are executable and cite
  two genuinely independent validation routes.
- [ ] Spec tests detect missing model labels, fixed constraints, convention
  declarations, failure states, and no-stale/no-preview-export rules.
- [ ] A detached adversarial review has no unresolved critical or major finding.
- [ ] Frozen original checksums, canonical g-file hash, and full tests pass.

## Decisions needed

None. The default model choice is explicit and versioned rather than inferred:
preserve signed total plasma current and axis pressure. Fixed derivative, fixed
source-ratio, beta-constrained, limited, conducting-wall, and time-dependent
circuit models remain separately named future extensions and cannot be selected
silently.
