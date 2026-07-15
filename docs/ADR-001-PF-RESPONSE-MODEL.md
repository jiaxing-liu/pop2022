# ADR-001: PF-current response requires a discretized free-boundary exact model

- Status: accepted after detached M3 adversarial review and F001–F007 repair
- Date: 2026-07-15
- Decision owners: OpenFusionLab scientific workflow

## Context

The qualified forward solver constructs a target analytic Solov'ev plasma and
then solves PF currents that reproduce its boundary flux. The requested product
operation reverses the direction: prescribe changed PF currents and ask for a
new LCFS. Merely adding coil flux to the old solution leaves the plasma source
and its support frozen and is not generally self-consistent.

PF currents also do not determine how pressure/current profiles evolve. A static
closure is required before a unique branch-local answer can be attempted.

## Decision

Adopt two explicit models:

1. M4 `frozen_source_preview`: fast superposition and local topology response,
   always `is_equilibrium=false` and never GEQDSK-exportable.
2. M5 `solovev_free_boundary_fixed_ip_paxis`: a structured-grid, free-space
   free-boundary Grad–Shafranov solve with prescribed PF currents, constant
   Solov'ev derivatives recomputed to preserve signed total plasma current and
   axis pressure, and continuation from a qualified state.

For the exact model, use a sparse finite-difference elliptic solve with
Green-integral plasma boundary values and analytic filament coil flux. Begin
with damped Picard iteration; retain an evidence-gated Newton/shape-derivative
fallback if Picard cannot meet the frozen gates. Track the axis, saddles, plasma
support, and LCFS as nonlinear unknown state.

The exact solver is restricted to the M6-qualified branch/current domain. It is
not a general time-dependent plasma/circuit or conducting-wall model.

The finite PF-matched forward result is an initialization/bridge oracle, not
assumed to solve the new free-boundary equations exactly. M5 independently
converges the analytic baseline current invariant, then constructs and gates a
`free_boundary_anchor` at the frozen PF currents. Exact continuation starts only
from that anchor. Before M6 the public exact current domain is empty; M6 must
publish a machine-readable qualified domain.

## Rejected alternatives

### Add PF flux and re-contour the frozen source

Accepted only as preview. It violates source-support consistency and cannot
support an equilibrium/GEQDSK claim.

### Refit a finite set of analytic homogeneous Solov'ev basis coefficients

Rejected as exact. A finite polynomial/logarithmic homogeneous basis does not in
general represent arbitrary filamentary coil vacuum fields on a moving boundary.
It may be studied later as a separately labelled surrogate/predictor.

### Keep `a,b` fixed

Rejected as the default closure because PF currents alone do not justify the
resulting changes in total plasma current and axis pressure. It remains a
possible explicitly named research mode.

### Keep total current and `a:b` fixed

Rejected as the default because it leaves axis pressure emergent. Preserving
`I_p` and `p_axis` uses both available constant Solov'ev source coefficients and
matches an established free-boundary profile-constraint pattern.

### Select TypeScript/WASM now

Deferred. M8 benchmarks portable implementations only after the Python exact API
and golden cases are qualified.

## Consequences

- M4 can deliver responsive preview behavior without an overstated physics
  claim.
- M5 is larger and is split into fixed-boundary, free-boundary, nonlinear, and
  topology sub-milestones.
- A continuation path and topology failures are first-class output, not UI-only
  concerns.
- A preview cannot be serialized as a successful equilibrium or GEQDSK.
- The exact model can change `a` and `b` while preserving its two declared global
  constraints; every output records both coefficients and profile validity.
- Preview/exact model-form disagreement may be first order; only the preview's
  internal geometric Taylor truncation is expected to be second order.
- Exact GEQDSK remains disabled until M6 separately qualifies SI CURRENT,
  profiles, Q/endpoint policy, COCOS/`2*pi`, PSIRZ, boundary, and third-party
  round-trips for the new equilibrium.
- Limited, beta-constrained, fixed-derivative, wall-coupled, or time-dependent
  cases require new model IDs.

## External evidence

- [FreeGS 0.8.2 creating equilibria](https://freegs.readthedocs.io/en/stable/creating_equilibria.html)
  documents nonlinear Picard iteration, free-space Green boundary values, and
  pressure/current constrained profiles.
- [TokaMaker primary paper](https://arxiv.org/abs/2311.07719) provides an
  independently implemented FEM free-boundary benchmark route.
- [Adaptive Newton free-boundary solver](https://arxiv.org/abs/2407.03499)
  documents the moving-boundary/current-constraint nonlinearity and motivates a
  stronger nonlinear fallback when Picard stalls.
