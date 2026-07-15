# OFL-FB-004 — exact free-boundary anchor and continuation specification

## Goal

Implement M5's Python reference model
`solovev_free_boundary_fixed_ip_paxis`: a self-consistent static free-boundary
Grad–Shafranov equilibrium at prescribed PF currents, first constructing and
bridge-qualifying an exact anchor and then tracing experimental nonzero current
paths with rollback and explicit topology failures.

## Frozen context

- Base: accepted M4 on `main` at
  `d2a486b97fcb62aa3bffed53f6334f01d6c506bb`.
- Physics authority: `PF_CURRENT_RESPONSE_MODEL.md` and
  `INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md`.
- Forward anchor: `solovev_fixed_boundary_green_pf`; preview remains the separate
  `frozen_source_preview` model.
- COCOS 3, `psi=Phi_p/(2*pi)`, signed current normalization, source signs and
  `(NZ,NR)` order are frozen.

## Scope

In scope:

1. second-order non-square sparse fixed-boundary `Delta*` solve and an independent
   residual/order oracle using polynomial/logarithmic manufactured solutions;
2. signed analytic-anchor current by independent polar-area/Gauss quadrature and
   Green-theorem boundary moments, with final/refinement agreement gates;
3. boundary-node-only free-space plasma Green integration, cache/direct held-outs,
   explicit source weights and no dense all-grid Green matrix;
4. nonlinear fixed-`Ip`/fixed-`p_axis` Solov'ev closure with moving axis-connected
   support, computed `a,b`, analytic prescribed coil flux, damping, residuals and
   immutable states;
5. exact `free_boundary_anchor` at frozen PF currents and all M3 bridge gates;
6. predictor/corrector current-path continuation with halving, rollback, exact
   zero-delta recovery, stationary-point/LCFS tracking and named failures;
7. atomic JSON/CSV/NPZ/PNG reference output and CLI for experimental M5 results.

Out of scope:

- M6 public current-domain qualification, external FreeGS/TokaMaker comparison,
  exact changed-current GEQDSK permission, or production-ready claims;
- arbitrary profiles, conducting walls, limiter equilibria, circuit/time
  evolution, general flux orientation, browser/portable/UI/deployment work;
- modifying the qualified forward oracle, original sources, signs, normalization
  or canonical gfile.

## Physical contract

On the positive-span COCOS-3 branch,

\[
\Delta^*\hat\psi_p=(a\hat R^2+b)\,\chi_{\Omega_p},\qquad
\hat\psi=\hat\psi_p+\sum_k\hat I_kG_k,
\]

with axis-connected core `Omega_p`. For each accepted iterate,

\[
a=(p_{axis}-p_b)/(\psi_b-\psi_a),\quad
b=(-I_p-aM_R)/M_{1/R}.
\]

The outer plasma-flux boundary equals the free-space Green integral of
`J_phi=-aR-b/R`; PF filament flux is analytic and not rasterized. Iterations are
gauge invariant; output alone shifts `psi_axis` to zero. Pressure and `F^2` may
not be clipped. `Ip`, `p_axis`, boundary `F` sign, COCOS and no-extra-`2*pi` are
explicit metadata.

## Numerical gates

- linear solve relative discrete residual `<=1e-10`;
- manufactured L2/Linf convergence order at least `1.8` on two rectangular-grid
  refinements and an independent stencil residual decrease;
- both continuum-current paths final refinement change and mutual difference
  `<=1e-6` relative; the legacy grid current must fail as the exact invariant;
- nonlinear update, production PDE, independent physical Green boundary,
  boundary cache, signed current, pressure, LCFS flux and source-support gates
  are exactly those frozen in the numerical specification and are never relaxed;
- minimum four-cell LCFS box margin, finite profile, definite tracked axis and a
  unique physical limiting saddle/axis-connected separatrix;
- bridge limits: axis/X `2e-3`, LCFS bidirectional `3e-3`, area `1e-2`, core
  field/span `1e-2`, relative `a,b` `2e-2`;
- continuation reaches exactly `s=1`; rejected attempts halve the step and never
  mutate the last accepted state; minimum step is at most `1/1024`.

## Truth and output contract

Every result has `model=solovev_free_boundary_fixed_ip_paxis` and preserves both
forward/exact anchor IDs. An accepted anchor has `is_equilibrium=true` but remains
`experimental_unqualified`, `exact_geqdsk_qualified=false` and
`geqdsk_export_allowed=false` until M6. All nonzero M5 paths use the same status.
Only `converged` carries field/source/LCFS arrays. Failure includes attempted
diagnostics, path progress and last accepted ID, with no stale equilibrium
payload. Owned outputs are atomically replaced; unowned directories are safe.

## Independent validation

- production sparse stencil versus closed-form manufactured solutions and a
  separately evaluated higher-order/interior residual;
- polar area/Gauss integration versus Green-theorem curve moments;
- cached boundary-node response versus direct chunked Green integration on held
  out nodes and refined source quadrature;
- stationary/LCFS extraction versus direct flux/ray/containment checks;
- zero path versus immutable exact anchor, refined continuation paths and
  up/down rollback tests.

## Failure states

Implement and test the M3 stable set, including `invalid_input`,
`nonfinite_state`, `linear_solve_failed`, `nonlinear_not_converged`,
`continuation_step_underflow`, `no_magnetic_axis`, `multiple_axis_candidates`,
`no_closed_core`, `no_separatrix`, `multiple_x_candidates`,
`ambiguous_topology`, `topology_changed`, `domain_contact`,
`source_support_mismatch`, `current_constraint_failed`,
`pressure_constraint_failed`, `profile_invalid`,
`unsupported_flux_orientation`, `outside_qualified_current_domain`, and
`conditioning_failure`.

## Done when

- [ ] manufactured fixed-boundary convergence and non-square order tests pass;
- [ ] the continuum invariant artifact freezes two converged independent values;
- [ ] free-space boundary/cache/direct residual tests pass without a dense
      all-domain Green matrix;
- [ ] the exact anchor converges and passes every predeclared bridge gate;
- [ ] zero perturbation exactly returns that anchor; small positive/negative and
      combined experimental paths converge with full diagnostics;
- [ ] path refinement, rollback/up-down, topology/domain/nonfinite/profile/stale
      mutations are executable and truthful;
- [ ] CLI/output round-trip and explicit GEQDSK rejection pass;
- [ ] targeted/full/checksum/gfile/detached adversarial review gates pass with no
      open Critical/Major finding.

## Capabilities considered

| Capability | Decision | Reason |
|---|---|---|
| repository `openfusionlab-delivery` skill | used | critical specification/review/fix/acceptance gates |
| NumPy/SciPy/SymPy/Matplotlib | used | existing project-local scientific runtime |
| FreeGS 0.8.2 | deferred | mandatory independent execution belongs to M6, not solver construction |
| Jupyter notebook | skipped | deterministic modules/tests/artifacts are the accepted oracle |
| UI/Figma/Opendesign/image generation | skipped | M5 has no product-design surface; reserved for M10 |

## Decisions needed

None. M3 already froze the physical closure, orientation, bridge thresholds and
pre-M6 experimental/export policy. Any inability to meet them is a failed M5
qualification, not permission to tune the contract.
