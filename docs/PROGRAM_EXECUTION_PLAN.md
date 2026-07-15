# OpenFusionLab complete execution plan

## Authorization and finish line

The owner authorized continuous execution of the remaining program on
2026-07-15. Milestones still use separate specifications, branches, tests,
adversarial reviews, fixes, and acceptance evidence, but an accepted milestone
automatically activates its successor. Ordinary implementation choices do not
pause the program.

Pause only when evidence cannot resolve a physical definition, normalization,
sign, `2*pi`, missing critical input, multiple physically valid solutions, or an
external credential/account state that blocks the affected operation. Continue
all independent work while a subtask is blocked.

The program is complete only when task 45 passes and the tested static site is
available on the approved `openfusionlab.com` domain with documented rollback.

## Status vocabulary

| State | Meaning |
|---|---|
| `FROZEN` | Implemented, tested, documented, tagged, and not to be rewritten silently |
| `QUALIFIED_LIMIT` | Implemented and validated, with a named qualification item still open |
| `ACTIVE_NEXT` | Next implementation/review milestone |
| `BLOCKED_DEP` | Defined but waits for an earlier accepted milestone |
| `PLANNED` | Sequenced future work; no implementation claim |

## Crosswalk for requested tasks 1–45

| No. | State | Evidence or remaining work |
|---:|---|---|
| 1 | FROZEN | path-complete inventory, source profiles, and `original_checksums.sha256` |
| 2 | FROZEN | Mathematica/MATLAB/Fortran analyses and code map |
| 3 | FROZEN | physics, SI normalization, COCOS 3, signs, Wb/rad, single-`2*pi` documents |
| 4 | FROZEN | physics/numerical/input-output/validation specifications |
| 5 | FROZEN | independent analytic coefficient solver and constraints |
| 6 | FROZEN | SymPy/NumPy/operator/derivative/rank/condition tests |
| 7 | FROZEN | explicit non-square `(Z,R)` flux grid |
| 8 | FROZEN | screened contour plus X-point-aware ray-root LCFS |
| 9 | FROZEN | eta matching surface, closure, arc-length resampling, points |
| 10 | FROZEN | contour/ray geometry cross-checks |
| 11 | FROZEN | circular-loop Green kernel, SciPy `m=k^2`, regularization tests |
| 12 | FROZEN | plasma mask/current/flux and convergence |
| 13 | FROZEN | independent/mirrored coil response matrices |
| 14 | FROZEN | rank/condition/residual-gated PF least squares |
| 15 | FROZEN | plasma, coil, total flux and plots/output bundle |
| 16 | FROZEN | M2 independently reconstructs four cases, coil-position systems, polar error, eta and all stored convergence metrics |
| 17 | FROZEN | 224-test baseline; every later milestone extends it |
| 18 | FROZEN | JSON/CSV/NPZ/PNG CLI output with diagnostics/versioning |
| 19 | FROZEN | centralized nondimensional-to-SI conversions |
| 20 | FROZEN | explicit pressure/F references and consistent profiles |
| 21 | FROZEN | strict GEQDSK model/writer and R-fastest PSIRZ |
| 22 | FROZEN | tolerant E/D reader and semantic round-trip |
| 23 | QUALIFIED_LIMIT | axis/interior Q has ray/contour and arclength/field-line validation; exact X-point element remains explicit last-interior hold |
| 24 | FROZEN | internal format, order, profile, current, boundary, and round-trip validation |
| 25 | FROZEN | FreeQDSK 0.5.2, eqdsk 0.8.0, external fixture, COCOS 3 |
| 26 | FROZEN | M2 detached scientific qualification passed with the exact-X q limitation retained |
| 27 | FROZEN | five adversarial findings fixed with regressions and detached re-review |
| 28 | FROZEN | qualified forward-oracle fix `f4a9f20d` and acceptance tag |
| 29 | FROZEN | M3 fixed-Ip/fixed-paxis free-boundary specification, exact anchor, range, failure, and export gates accepted |
| 30 | FROZEN | M4 frozen-source response, adaptive derivative oracle, trust/topology gates, atomic non-equilibrium output |
| 31 | FROZEN | M5 nonlinear equilibrium continuation, exact-anchor bridge and path refinement |
| 32 | FROZEN | M5 topology/failure state machine, atomic truth output and adversarial repair |
| 33 | ACTIVE_NEXT | M6 nonlinear solver and exact-GEQDSK qualification |
| 34 | PLANNED | M7 versioned browser contract and golden corpus |
| 35 | PLANNED | M8 browser-core ADR and benchmark |
| 36 | PLANNED | M9 portable forward/response core in Web Worker |
| 37 | PLANNED | M10 design system and M11 main site implementation |
| 38 | PLANNED | M10/M11 Equilibrium Explorer |
| 39 | PLANNED | M11 quantitative result panels |
| 40 | PLANNED | M12 local export bundle |
| 41 | PLANNED | M12 import and IndexedDB history |
| 42 | PLANNED | M13 Python/browser parity and cross-browser matrix |
| 43 | PLANNED | M10 design plus M13 interaction/visual/performance qualification |
| 44 | PLANNED | M14 Cloudflare preview, production domain, HTTPS, cache, analytics |
| 45 | PLANNED | M15 independent release qualification |

Counting list entries is misleading: 25 entries have implementations, but the
remaining inverse solver, portable core, product design, browser application,
and deployment are larger than most foundation entries.

## Milestone execution sequence

### M2 — independent forward-solver qualification and final freeze

Maps to 16, 23, 26–28. Risk: critical. Review mode: fresh context or detached.

State: complete. The qualified oracle retains `PASS_WITH_LIMITATIONS` solely for
the exact-X GEQDSK q endpoint policy; all review defects are resolved.

Deliver:

- raw-source re-derivation of equations, normalization, signs, COCOS, and
  `2*pi` without production helpers;
- independent numerical spot calculators for basis/operator, Green kernel,
  plasma current, PF response, geometry, SI fields, CURRENT, and Q;
- mutation tests that prove existing tests catch sign, `k/m`, order, gauge,
  rank, and stale-result faults;
- audit of four cases, coil-position evidence, polar LCFS error, and eta trends;
- an explicit exact-X-point Q policy and resulting production qualification;
- severity-ranked findings, regression fixes, full re-review, tag, and immutable
  baseline manifest.

Exit: zero open critical/major findings. If the mathematical X-point Q limit is
not finite/unique, retain `PASS_WITH_LIMITATIONS`; do not fabricate a boundary
value.

### M3 — define PF-current change as a well-posed physics problem

Maps to 29. Risk: critical. This is a specification milestone, not UI coding.

State: complete after detached review, six Major and one Minor repair, and
detached focused re-review. The accepted exact model is
`solovev_free_boundary_fixed_ip_paxis`; M4 preview remains non-equilibrium.

Define two separately named modes:

1. **Preview / frozen-source response** — change PF flux while holding the
   baseline plasma-current distribution fixed. Fast and useful, but never called
   a new equilibrium.
2. **Re-equilibrated solution** — solve a stated Grad-Shafranov problem with
   explicit profile/current/circuit constraints and recompute axis, saddles,
   separatrix, and diagnostics.

The milestone decides, from equations and benchmarks, whether the first exact
implementation can remain in a constrained Solov'ev family or requires a true
free-boundary discretized solver. It freezes unknowns, constraints, conserved
quantities, input ranges, topology policy, success/failure semantics, and
external benchmark.

If both reduced and full models are useful, expose both with non-overlapping
labels rather than silently choosing one.

### M4 — local response and interactive preview

Maps to 30. Risk: high.

- unless M3 proves a reduced equilibrium derivative is already well-posed, M4
  computes only **frozen-source field/topology preview** derivatives of axis-like
  extrema, saddles, contour intersections, shape summaries, and topology margins
  with respect to independent PF current variables; every result carries
  `model=frozen_source_preview` and `is_equilibrium=false`;
- use analytic/implicit derivatives where justified and central/adaptive finite
  differences as an independent oracle;
- report validity radius, conditioning, truncation error, and topology-distance
  warnings;
- guarantee zero perturbation returns the frozen baseline;
- distinguish second-order preview geometric Taylor error from the generally
  first-order model-form difference to the exact equilibrium;
- package a fast preview API that cannot be serialized or displayed as an exact
  equilibrium;
- if M3 finds even this preview physically misleading for the supported product,
  defer M4 until M5 rather than manufacturing response values.

### M5 — nonlinear continuation and topology/failure engine

Maps to 31–32. Risk: critical.

Implement accepted M3 equations by first converging analytic anchor invariants,
constructing a bridge-qualified exact free-boundary anchor at frozen PF currents,
then continuing from that exact anchor:

- predictor/corrector steps and adaptive current step size;
- nonlinear residual/Jacobian diagnostics and rollback;
- axis and stationary-point search with Hessian classification;
- LCFS reconstruction and matching updates;
- branch identity tracking and topology event detection;
- explicit states for no closed surface, no X point, multiple candidates,
  limiter contact, ill-conditioning, divergence, out-of-domain, and stale data;
- atomic result replacement only after a successful solve.

After the exact solver passes its own residual gates, compute its local
re-equilibrated derivatives as a separate `model=re_equilibrated` output. Never
reuse the M4 preview Jacobian under this label.

If a full free-boundary solver is selected, split implementation into fixed-
boundary nonlinear solve, circuit coupling, free-boundary iteration, and topology
extraction sub-milestones, each with its own gate.

### M6 — nonlinear solver qualification

Maps to 33. Risk: critical; detached independent review required.

Validate analytic-invariant convergence, the forward-to-exact anchor bridge,
exact-anchor zero perturbation, forward/inverse closure, the M4 preview's
internal Taylor error and its separately measured generally first-order
model-form difference to M5, linear/nonlinear overlap, path
refinement, up/down current hysteresis checks, mesh/step convergence, topology-
event reproducibility, and multiple baseline cases. Compare against an
independent maintained equilibrium solver or provenanced published benchmark.

Exit: freeze `supported_current_domain.json`, golden responses, and the separate
exact-GEQDSK SI/CURRENT/profile/Q/COCOS/PSIRZ/third-party gate; unsupported
regions fail explicitly and are never clipped.

### M7 — stable product and browser contract

Maps to 34. Risk: high.

Freeze versioned schemas for cases, coils, solve requests, results, diagnostics,
failures, provenance, arrays, downloads, forward compatibility, and migrations.
Generate JSON Schema/TypeScript types from one source where practical. Provide
golden rectangular-grid cases and failure fixtures.

### M8 — browser-compute architecture decision

Maps to 35. Risk: high.

Benchmark pure TypeScript, Rust/WASM, and a Python-in-browser option using the
same golden work: accuracy, elliptic integrals, nonlinear linear algebra,
contouring, bundle size, startup, memory, Web Worker transfer, browser support,
debuggability, and maintenance. Record the decision in an ADR; do not select by
preference alone.

Likely UI stack candidates may be prototyped, but no framework or numerical
language is frozen until the benchmark passes.

### M9 — portable numerical core

Maps to 36. Risk: critical for scientific parity.

Port the frozen forward core first, then preview and re-equilibrated modes. Run
all compute in Web Workers with cancellation, progress, deterministic seeds,
transferable typed arrays, and memory limits. Every scalar/array and failure state
is compared with the Python oracle, including non-square grids and sign cases.

### M10 — product design system and Figma compositions

Maps to the design portions of 37–39 and 43. Risk: high product quality.

Use the installed Figma capabilities in this order:

1. `figma:figma-generate-library` + `figma:figma-use` for variables, tokens,
   themes, typography, grids, components, states, and chart grammar;
2. `figma:figma-generate-design` + `figma:figma-use` for complete desktop,
   tablet, and mobile screens;
3. motion skills only for deliberate reduced-motion-safe transitions.

Re-inventory available plugins at task start. A tool called Opendesign is not
currently verified; install/use it only after exact provenance, permissions,
license, and value are established.

Design with representative success, warning, non-converged, topology-change,
long-number, negative-current, asymmetric, and mobile datasets. Require WCAG
2.2 AA annotations and a fresh-context aesthetic/accessibility review.

### M11 — main site, explorer, and result experience

Maps to 37–39. Risk: high.

Implement a static/local-first OpenFusionLab site with:

- home, project/model explanation, experiment guide, assumptions/limits, and
  data-format documentation;
- Equilibrium Explorer case/input/coil controls;
- R-Z flux visualization with LCFS, matching surface, axes, X points, coils,
  before/after comparison, preview/exact status, zoom/pan/reset;
- coefficients, currents, geometry, shape, residual, rank/condition, warnings,
  solver/model/version, and provenance;
- explicit no-success presentation for failed/non-converged results.

Do not add a traditional backend, account system, database, or personal-name
branding without a separate requirement.

### M12 — local import, export, and history

Maps to 40–41. Risk: high data integrity.

Generate JSON, all requested CSVs, binary flux, PNG/SVG, GEQDSK, and a manifest-
hashed ZIP entirely in-browser. Re-import every exported type that claims
round-trip support. Store recent cases/results in versioned IndexedDB with
migrations, quotas, clear/delete controls, and no server dependency.

### M13 — browser qualification and visual optimization

Maps to 42–43. Risk: critical for parity, high for UI.

- Python/browser golden comparison for every field and failure state;
- GEQDSK semantic comparison with both third-party readers in CI/reference jobs;
- Chromium/Firefox/WebKit, desktop/tablet/mobile, non-square grids, units/signs;
- component, property, integration, end-to-end, keyboard, axe, manual
  accessibility, 200% zoom, and reduced-motion tests;
- pinned Playwright screenshot baselines with human diff review;
- performance budgets for load, interaction, preview, exact solve, memory, and
  worker cancellation;
- Figma/code visual reconciliation and independent aesthetic review.

### M14 — Cloudflare preview and production deployment

Maps to 44. Risk: high external state.

Use a static Cloudflare Pages deployment unless accepted requirements introduce
server behavior. Before any write:

- safely load `.env` without sourcing it as shell code or printing values;
- verify token status and least-privilege account/zone scope;
- export/redact the current Pages/DNS/custom-domain state and define rollback;
- decide Git integration versus Direct Upload before project creation, because
  Cloudflare documents that a Direct Upload project cannot later switch to Git
  integration;
- deploy an immutable preview, run smoke/E2E/security/header tests, then promote;
- associate the custom domain through the Pages custom-domain API/workflow before
  DNS changes, preserve unrelated records, verify HTTPS, redirects, CSP, caching,
  compression, and rollback;
- enable privacy-conscious basic analytics only after documenting the injected
  beacon/CSP effect.

The intended public routes are `https://openfusionlab.com/` and an explorer route
under the same origin unless discovery justifies a subdomain. Production remains
public. Add authentication only to previews or administrative surfaces that
actually need it; credentials are secrets, never client code or Git data.

Official deployment references:

- <https://developers.cloudflare.com/pages/get-started/direct-upload/>
- <https://developers.cloudflare.com/pages/configuration/custom-domains/>
- <https://developers.cloudflare.com/fundamentals/api/get-started/create-token/>
- <https://developers.cloudflare.com/web-analytics/about/>

### M15 — independent release qualification

Maps to 45. Risk: critical; detached scientific, security, and UI reviews.

From clean environments, reproduce Python and browser golden cases, third-party
GEQDSK compatibility, all import/export round trips, failure truthfulness,
cross-browser/accessibility/visual/performance gates, deterministic build, asset
and dependency licenses, deployed headers/TLS/domain, analytics disclosure, and
rollback. Publish limitations prominently, including any surviving QPSI or model
domain restriction.

Exit: zero open critical/major findings, production smoke tests pass, release tag
and immutable artifact hashes are recorded, `HANDOFF.md` is complete, and the
program stops.

## Standard workflow inside every milestone

1. Create a branch and `workflow/tasks/<id>/manifest.json` from the accepted
   predecessor commit.
2. Freeze goal, inputs, scope, physical/design contract, risk, capabilities, and
   executable done conditions; pass the spec gate.
3. Implement the smallest coherent slice with mutation-worthy tests; commit and
   pass the implementation gate.
4. Perform read-only adversarial review. High/critical tasks use fresh-context or
   detached review and raw artifacts rather than builder conclusions.
5. Resolve every critical/major finding with a regression; re-review the original
   failure and adjacent paths.
6. Run targeted and full relevant suites, integrity/hash checks, update docs and
   handoff, pass acceptance, merge, tag when meaningful, and activate the next
   milestone.

## Global release invariants

- Original files and frozen baselines never change silently.
- COCOS, signs, units, `2*pi`, array order, model name, and validity domain travel
  with every result.
- A preview is never labelled equilibrium; failure never reuses stale success.
- Python remains the numerical oracle until browser parity is independently
  accepted.
- A screenshot cannot validate physics, and passing numbers cannot validate UI.
- No secret enters Git, logs, browser bundles, screenshots, or downloaded cases.
- No DNS record is overwritten without a snapshot, exact diff, verification, and
  rollback path.
