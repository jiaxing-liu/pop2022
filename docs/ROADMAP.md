# OpenFusionLab equilibrium roadmap

## Program objective

Build a trustworthy, local-first Solov'ev Equilibrium Explorer whose browser
results remain traceable to the validated Python reference implementation. The
program now includes the future inverse/free-boundary and browser work requested
by the owner. The detailed 1–45 crosswalk, expanded milestone sequence, deployment
rules, and continuous authorization are in `PROGRAM_EXECUTION_PLAN.md`.

The completed Stage 1/2/2.5 baseline remains immutable evidence. New work extends
it; it does not silently reinterpret it.

## Frozen foundation

| Baseline | State | Evidence |
|---|---|---|
| Stage 1/2/2.5 solver | Complete | `stage-2.5-review-candidate` |
| External GEQDSK and COCOS review | Complete | `stage-2.5-external-validation-pass` |
| Independent forward-oracle qualification | Complete with named Q limit | `f4a9f20defe61c0fa6b397d0caca21053287df37` |
| Canonical convention | Frozen | COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi` |
| Canonical g-file | Frozen | SHA-256 `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| Known qualification limit | Open limitation | Exact separatrix/X-point Q uses a documented last-interior hold |

## Milestones

### M1 — delivery workflow bootstrap

State: complete; acceptance-tested ref
`614493b2f93043b33b119cebae6effc0a72ade84`.

Deliver the repository skill, deterministic gates, evidence templates, roadmap,
adversarial-review protocol, UI validation policy, and a completed self-review
cycle. No scientific or browser product code changes are in scope.

Exit criteria:

- the completed validation branch is fast-forwarded into `main` and tagged;
- material tasks have a versioned manifest and five evidence artifacts;
- high/critical-risk work cannot pass without fresh-context or detached review;
- open critical/major findings block acceptance;
- process tests and the full scientific baseline pass;
- M1 is merged to `main`, then work stops.

### M2 — independent scientific qualification

State: complete after detached implementation review, Major-finding repair, and
detached fix re-review. The exact-X q hold remains a named limitation.

Conduct a fresh-context, read-only audit of the frozen analytic solution,
Green-function integration, PF matching, SI conversion, COCOS 3 mapping, and Q
boundary policy. Recalculate selected quantities from raw sources without using
production helpers. Decide whether to retain the exact-X-point Q hold, replace it
with a justified asymptotic treatment, or keep GEQDSK at
`PASS_WITH_LIMITATIONS`.

Exit criteria include two independent numerical paths, mutation tests for every
frozen convention, a severity-ranked review report, and no unexplained sign,
unit, topology, ordering, or `2*pi` conflict.

### M3 — PF-current response physics specification

State: active next; M2 is scientifically qualified and this specification is the
only implementation milestone now authorized.

Freeze what “change PF current and observe the new LCFS” means before coding.
These are different products and must never share a label:

1. **Frozen-source field response:** superpose changed coil flux on the existing
   plasma-current distribution. This is a fast diagnostic, not a new MHD
   equilibrium.
2. **Constrained re-equilibration:** solve a clearly stated reduced model while
   allowing selected plasma quantities or Solov'ev parameters to change.
3. **Self-consistent free-boundary equilibrium:** solve Grad-Shafranov with
   plasma-boundary and circuit constraints. This is the physically general route
   and substantially larger than a contour update.

The milestone produces a governing-equation specification, well-posed inputs,
existence/failure criteria, conserved quantities, independent benchmarks, and an
architecture decision. It does not disguise option 1 as option 3.

### M4 — reference response/free-boundary engine

State: planned; blocked on an accepted M3 decision.

Implement the selected model in Python first. Preserve the Stage 2 forward solver
as an oracle. Require dimensional and nondimensional tests, manufactured
solutions, current/flux sign tests, topology event handling, continuation and
failure diagnostics, mesh and solver convergence, and benchmark comparison with
an independent equilibrium code or published dataset.

If the accepted scope is a full free-boundary solver, split M4 into separately
accepted sub-milestones: circuit/field model, fixed-boundary nonlinear solve,
free-boundary iteration, topology extraction, and qualification.

### M5 — portable numerical-core decision and implementation

State: planned; blocked on stable Python APIs and golden cases.

Benchmark pure TypeScript, Rust/WebAssembly, and a Python-in-browser option
against bundle size, startup latency, numerical reproducibility, elliptic-integral
support, threading, maintainability, and deployment constraints. Record the
choice in an ADR. Port only frozen interfaces and compare every golden result to
the Python oracle on rectangular grids and adverse cases.

### M6 — product and visual design system

State: planned; may conduct non-code discovery after M3 inputs/outputs stabilize.

Define user journeys, information hierarchy, design principles, tokens,
components, chart grammar, responsive layouts, motion policy, empty/loading/error
states, and accessibility behavior. Use the installed Figma library/design skills
with `figma-use`; evaluate any additional design plugin, including a tool named
Opendesign, only after its exact package, provenance, permissions, and availability
are verified.

Exit criteria include approved desktop/tablet/mobile compositions, component
variants, keyboard flows, WCAG 2.2 AA annotations, representative scientific data,
and an adversarial aesthetic/accessibility review.

### M7 — browser explorer

State: planned; blocked on M5 and M6.

Implement a local-first browser application around the portable core. Initial
scope covers inputs, solve controls, R-Z visualization, axis/X/LCFS/matching/PF
overlays, diagnostics, download bundles, GEQDSK export, and explicit model status.
No server, account system, database, or cloud deployment is implied without a new
decision.

Require component, property, integration, end-to-end, accessibility, visual
regression, performance, and Python-oracle parity tests. Never hide a failed or
non-converged solve behind a plausible plot.

### M8 — integrated qualification and release candidate

State: planned; blocked on M7.

Run a fresh-context physics review, code/security review, UX/accessibility review,
cross-browser test matrix, deterministic-build check, provenance/license audit,
and reproducibility exercise from a clean environment. Release only with zero
open critical/major findings and explicit limitations.

## Dependency chain

```text
frozen Stage 1/2/2.5 + external validation
                    |
                    v
M1 workflow -> M2 scientific qualification -> M3 response definition -> M4 reference engine
                                                        |                    |
                                                        v                    v
                                                   M6 design system      M5 portable core
                                                        \                    /
                                                         v                  v
                                                           M7 browser
                                                               |
                                                               v
                                                        M8 qualification
```

## Scope-control rule

Continuous program execution is authorized, but only one implementation
milestone is active at a time. Each begins from a dedicated branch and accepted
task specification and is merged only after review/fix/acceptance. Its successor
then activates automatically. Physical ambiguity or an external blocker pauses
only the affected work as defined by `PROGRAM_EXECUTION_PLAN.md`.
