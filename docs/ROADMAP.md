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

State: complete after detached review and repair of six Major plus one Minor
finding.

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

The accepted decision keeps option 1 as `frozen_source_preview` with
`is_equilibrium=false`. The exact model is a discretized free-boundary solve that
preserves an independently converged continuum `I_p` and axis pressure, first
constructs a bridge-qualified exact anchor, and exposes no public exact current
domain until M6.

### M4 — local frozen-source response

State: complete after detached review, repair of five Major and three Minor
findings, and detached focused re-review.

Implement PF group field superposition, critical-point/shape derivatives,
central-difference verification, topology/conditioning margins, and a fast API.
It remains non-equilibrium and cannot export GEQDSK. Its second-order geometric
Taylor error is separate from the generally first-order model-form difference to
M5.

### M5 — exact free-boundary anchor and nonlinear continuation

State: accepted and frozen at `d27e92a`; all initial adversarial findings are
resolved and the full repository passes.

Implement fixed-boundary manufactured solves, continuum anchor-current
convergence, Green free-space boundary, exact-anchor bridge, moving source,
fixed-`I_p`/fixed-`p_axis` closure, continuation, topology, and atomic failures.
All nonzero M5 paths remain experimental until M6.

### M6 — nonlinear and exact-GEQDSK qualification

State: accepted and frozen at `m6-local-domain-geqdsk-accepted`.

Run detached scientific review, grid/box/path/topology/mutation tests, actual
FreeGS comparison, supported-domain freeze, and a separate exact GEQDSK
SI/CURRENT/profile/Q/COCOS/PSIRZ/two-reader gate.

### M7–M9 — qualified response, single Kernel contract and local service

State: accepted through M9. `OFL-SVC-002` passed detached adversarial repair,
real container exact/backup/restore validation and the complete repository gate;
the accepted tag is `local-service-v1-accepted`.

M7 freezes the qualified exact/preview response contract, fully replayed local
response evidence and measured workload.  ADR-002 freezes one independently
callable Python Kernel, a thin browser, Cloudflare Pages/Tunnel and the local
container/storage/backup boundary.  M8 now freezes a strict v1 facade,
operation-discriminated schemas/types, content-addressed artifacts and live
scientific goldens.  Generic forward results are explicitly reference-only;
only certificate-bound exact GEQDSK is export-authorized.  M9 implements
synchronous preview plus asynchronous exact/GEQDSK API/worker jobs, same-host
SQLite metadata and content-addressed local artifacts.

### M10–M13 — design system, site/explorer, local data, browser qualification

State: M10 through M13 are accepted. Their frozen tags are
`product-design-v1-accepted`, `site-explorer-v1-accepted`, the M12 accepted ref,
and `browser-qualification-v1-accepted`; M14 deployment and the product-domain
follow-up are also accepted below.

Create the visual system and responsive main site/Explorer, API job/result
states, import/export/IndexedDB, then qualify Kernel-to-API-to-browser transport
parity, WCAG 2.2 AA, cross-browser behavior, visuals and performance.  No
scientific algorithm is ported to the browser.

M10 provides semantic tokens, product/truth-state rules, code-native responsive
home/Explorer compositions, content-addressed accepted plot samples, 18
deterministic screenshots, accessibility checks and detached adversarial repair.
M11 turns that contract into a production React thin client against the M9
service: fail-closed runtime contracts, signed coupled-current controls,
preview/exact asynchronous truth states, request/result identity binding,
response-only R-Z rendering and a 23-image production matrix. It adds no browser
scientific implementation. M12 freezes integrity-checked downloads, strict
import and versioned browser-local non-secret history after four-Major repair.

### M14–M15 — Cloudflare deployment and independent release acceptance

State: M14 and follow-up OFL-DOMAIN-002, OFL-TARGET-002, OFL-UI-003 and
OFL-RSP-004 are accepted. The versioned bilingual two-mode client is live
primarily at `equilibrium.openfusionlab.com`; `openfusionlab.com` is a
path/query/fragment-preserving compatibility entry. The authenticated API uses a
healthy outbound Tunnel with no host port and one networkless Python worker.
Current exact/verified GEQDSK, four-family target forward design, dynamic
mirrored/independent PF topology, wider experimental current response,
connector outage, schema-4 backup/restore, Pages/domain rollback and
restoration passed with all unrelated DNS preserved. Qualified radius-`0.02`
physics remains frozen; wider states are explicitly experimental and fail
atomically. All release reviews' Major findings are resolved. M15 is the next
independent availability/capacity milestone and has not started.

Deploy preview-first with tested rollback and secret hygiene, then configure
Pages at `equilibrium.openfusionlab.com` with the root compatibility alias and
an outbound Tunnel at
`api.openfusionlab.com`, including auth, HTTPS, cache/analytics and campus-host
outage behavior. Release only after fresh scientific, security, data-recovery,
UX/accessibility, deterministic-build, provenance and clean-environment review
with zero open Critical/Major findings.

## Dependency chain

```text
frozen Stage 1/2/2.5 + external validation
                    |
                    v
M1 workflow -> M2 qualification -> M3 response definition -> M4 preview
                                                             |
                                                             v
                                                       M5 exact solver
                                                             |
                                                             v
                                                        M6 qualification
                                                             |
                                                             v
                                               M7 response -> architecture
                                                             |
                                                             v
                                               M8 Kernel contract -> M9 service
                                                             |
                                                             v
                                                 M10-M13 design/browser QA
                                                             |
                                                             v
                                                   M14-M15 deploy/release
```

## Scope-control rule

Continuous program execution is authorized, but only one implementation
milestone is active at a time. Each begins from a dedicated branch and accepted
task specification and is merged only after review/fix/acceptance. Its successor
then activates automatically. Physical ambiguity or an external blocker pauses
only the affected work as defined by `PROGRAM_EXECUTION_PLAN.md`.
