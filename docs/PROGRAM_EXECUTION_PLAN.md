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
available primarily on the approved `equilibrium.openfusionlab.com` product
domain, with the root compatibility entry and documented rollback.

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
| 33 | FROZEN | M6 qualified local nonlinear/current/GEQDSK domain plus M7 exact-response replay |
| 34 | FROZEN | M8 strict versioned Kernel/API schemas, transport types and golden corpus |
| 35 | FROZEN | M8 single-Python-Kernel facade/API boundary; browser scientific-port choice is retired |
| 36 | FROZEN | M9 containerized API, exact worker, SQLite queue and artifact service using the same Kernel |
| 37 | FROZEN | M11 production static public site and protected one-Kernel Explorer |
| 38 | FROZEN | M11 signed current controls, response-only R-Z plot and exact/preview/stale/failure states |
| 39 | FROZEN | M11 transported diagnostics, provenance, structured errors and semantic result identities |
| 40 | FROZEN | M12 server-generated scientific exports plus verified browser download/manifest bundle |
| 41 | FROZEN | M12 strict JSON import and bounded non-secret IndexedDB recent history |
| 42 | FROZEN | M13 live Kernel/API/browser parity, asymmetric grids and signed artifact binding accepted |
| 43 | FROZEN | M13 three-engine interaction, A/AA, visual and frozen performance budgets accepted |
| 44 | FROZEN | M14 Pages/Tunnel plus OFL-DOMAIN-002 two-mode subdomain deployment, live exact/target/browser qualification, outage and complete rollback/restore accepted |
| 45 | ACTIVE_NEXT | M15 independent release qualification is next; token rotation, separate backup/capacity and fresh production attack remain undone |

Tasks 1–44 now have accepted implementations or an explicitly qualified
limitation; M10–M12 also freeze the implemented product portions of 43.
The remaining browser qualification and deployment work is larger than many
foundation entries.  The local inverse/current-change
solver is accepted only inside its frozen M6 domain; this is not a claim of an
unrestricted tokamak free-boundary solver.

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

### M7 — qualified response contract and workload gate

Maps to the scientific prerequisite for 34–36. Risk: critical.

State: accepted at `m7-qualified-response-accepted` after five-Major repair,
full PF1/PF2/PF4 endpoint replay, detached re-review and 356-test full suite.

M7 freezes certificate-bound exact requests, non-equilibrium preview truth,
same-current `model_form_difference`, h/h2 response evidence and measured
preview/exact/GEQDSK workload.  The owner selected one Python scientific Kernel
on the local server and explicitly retired a second browser scientific
implementation.

### Architecture gate — single Python Kernel and local containers

Maps to the architecture prerequisite for 34–44. Risk: high.

State: accepted at `single-python-kernel-architecture-accepted`; M8 is active
next.

Accept ADR-002, same-host container/service/storage/backup architecture and this
revised plan.  Freeze Cloudflare Pages plus outbound Tunnel, a thin client, one
API preview cache, one asynchronous exact worker, SQLite WAL metadata/queue,
content-addressed local artifacts and tested backup/migration.  Detached review
found six Major operational/security gaps; all are resolved by hard job-process
deadlines, explicit network membership, idempotency/numeric admission bounds,
exact cross-origin session rules, least-privilege containers and secret-literal
mutation tests.

### M8 — stable Python Kernel facade and product contracts

Maps to 34–35. Risk: high; detached review.

Expose the accepted solver through an independently callable, transport-neutral
Python Kernel facade.  Freeze versioned schemas for cases, coils, preview/exact
requests, job/result diagnostics, named failures, provenance, arrays, downloads
and migrations.  Generate JSON Schema and TypeScript *transport types* from the
Python-owned source; generated types contain no scientific algorithms.

Provide golden non-square cases, exact/preview truth fixtures, outside-domain,
nonconvergence, topology and version-mismatch failures.  Kernel import/CLI tests
must run without FastAPI, SQLite, Docker, Cloudflare or Node.

### M9 — local API, job worker and persistent service

Maps to 36. Risk: high for security/data integrity and critical at the Kernel
truth boundary; detached review.

Implement one image with separate API/worker commands, an internal-only Compose
network, SQLite WAL durable job leases/events, a content-addressed artifact
store, atomic success publication, cancellation/heartbeat/recovery, auth/CSRF/
CORS/rate limits, health/readiness, disk quotas and structured redacted logs.

Preview is synchronous and bounded.  Exact equilibrium/GEQDSK are queued and
one-concurrent-job.  Add online backup, checksum manifest, fresh-root restore
drill, schema migration and host-migration tests.  `cloudflared` configuration
is locally testable but external Tunnel/DNS state remains M14 scope.

### M10 — product design system and responsive compositions

Maps to the design portions of 37–39 and 43. Risk: high product quality.

State: accepted and frozen at `product-design-v1-accepted`.  Figma and an exact
trusted Opendesign capability were unavailable in the active environment, so
the accepted alternative is auditable code-native tokens/HTML/CSS/SVG with
pinned Playwright/axe evidence.  It remains design-only and imports no Kernel or
service runtime.

Inventory and use the best available design capabilities (Figma, Opendesign or
an independently proven alternative) in this order:

1. `figma:figma-generate-library` + `figma:figma-use` for variables, tokens,
   themes, typography, grids, components, states, and chart grammar;
2. `figma:figma-generate-design` + `figma:figma-use` for complete desktop,
   tablet, and mobile screens;
3. motion skills only for deliberate reduced-motion-safe transitions.

Re-inventory skills/plugins at task start. Install/use Opendesign only after its
exact provenance, permissions, license and ability to preserve the repository's
design-evidence workflow are established.  If unavailable, use Figma/code-native
tokens and record that limitation rather than claiming tool use.

The accepted evidence covers exact success, warning, non-convergence,
topology-change, long signed currents, service/offline/integrity failures and
mobile/reflow layouts.  Kernel v1 exposes only its qualified canonical case;
other paper cases remain validation material rather than false selectable
capabilities.  WCAG 2.2 AA checks and detached aesthetic/accessibility/
scientific-truth review passed after five findings were repaired.

### M11 — main site, explorer, and result experience

Maps to 37–39. Risk: high.

State: accepted at `site-explorer-v1-accepted` after three-Major/two-Minor
adversarial repair and detached re-review. M12 and M13 subsequently passed their
own detached acceptance cycles.

Implement a static OpenFusionLab thin client with:

- home, project/model explanation, experiment guide, assumptions/limits, and
  data-format documentation;
- Equilibrium Explorer case/input/coil controls backed by the versioned API;
- R-Z flux visualization with LCFS, matching surface, axes, X points, coils,
  before/after comparison, preview/exact status, zoom/pan/reset;
- coefficients, currents, geometry, shape, residual, rank/condition, warnings,
  solver/model/version, and provenance;
- explicit queued/running/cancelled/offline/version-mismatch/no-success
  presentation for failed/non-converged results.

The browser never recomputes scientific fields.  Initial compute is a protected
single-user beta using the accepted secret boundary; public documentation and
frozen examples remain public.  Do not add personal-name branding.

Accepted M11 adds complete capability-content validation, request/provenance/
state identity binding, structured error preservation and deterministic home,
preview, exact, stale and failure images across desktop/tablet/mobile/reflow.
The M11 complete repository gate reported 445 passed and one documented
external-oracle environment skip. M12 subsequently added the verified data
surfaces without changing the browser-science boundary.

### M12 — local import, export, and history

Maps to 40–41. Risk: high data integrity.

State: accepted after four-Major adversarial repair at
`f17a9f437e9b4d6e906b316773e50191c8a51db7`; all original attacks passed in a
fresh detached worktree. The complete gate reports 455 passed, one inherited
FreeGS environment skip and 41/41 Chromium scenarios. M13 subsequently passed.

The Python Kernel/server generates scientific JSON, CSV, binary flux, PNG/SVG
and GEQDSK.  The browser downloads and may package returned immutable files into
a manifest-hashed ZIP without modifying scientific content.  Re-import every
supported case/result format.  Store recent cases, job IDs and result references
in versioned IndexedDB with migrations, quotas and clear/delete controls; server
metadata/artifacts remain independently backed up.

### M13 — browser qualification and visual optimization

Maps to 42–43. Risk: critical for parity, high for UI.

State: accepted after detached review and five-finding repair at `4d130c0`.
The one-command acceptance reports 456 Python tests, 65 browser unit tests,
41 strict Chromium scenarios, 15 Chromium/Firefox qualification scenarios and
7 digest-pinned read-only WebKit scenarios. Eight live Kernel envelopes and
858 semantic leaves pass. M14 subsequently passed.

- direct Kernel versus API/serialized/browser-consumed golden comparison for
  every field and failure state (there is no second browser Kernel);
- GEQDSK semantic comparison with both third-party readers in CI/reference jobs;
- Chromium/Firefox/WebKit, desktop/tablet/mobile, non-square grids, units/signs;
- component, property, integration, end-to-end, keyboard, axe, manual
  accessibility, 200% zoom, and reduced-motion tests;
- pinned Playwright screenshot baselines with human diff review;
- performance budgets for load, interaction, API preview, queued exact solve,
  memory, job polling and cancellation/recovery;
- Figma/code visual reconciliation and independent aesthetic review.

### M14 — Cloudflare preview and production deployment

State: M14 and OFL-DOMAIN-002 are accepted. The immutable 37-file two-mode
bundle is live at `equilibrium.openfusionlab.com`; the root redirects as a
compatibility entry. The authenticated API uses a healthy outbound Tunnel and
no host port. Current exact/verified GEQDSK, target forward design, connector
outage, 24/24 container evidence, schema migration/restore, Pages/domain
rollback and restoration passed. The partial-journal Major is repaired. A
physically separate backup/capacity gate remains for M15.

Maps to 44. Risk: high external state.

Use Cloudflare Pages for static content and an outbound Cloudflare Tunnel to the
accepted local API. Before any write:

- safely load `.env` without sourcing it as shell code or printing values;
- verify token status and least-privilege account/zone scope;
- export/redact the current Pages/DNS/custom-domain state and define rollback;
- decide Git integration versus Direct Upload before project creation, because
  Cloudflare documents that a Direct Upload project cannot later switch to Git
  integration;
- deploy immutable Pages/API previews, run smoke/E2E/security/header/outage and
  exact-job tests, then promote;
- journal the custom domain, create only the exact proxied apex CNAME required
  for Pages activation, preserve unrelated records, then verify HTTPS, redirects,
  CSP, caching, compression, canonical identity and rollback;
- create/protect `api.openfusionlab.com` without opening an origin port; validate
  Tunnel/application-auth behavior and rollback;
- retain `no-transform` on root HTML so automatic browser-beacon injection stays
  outside the accepted client; edge request analytics may remain enabled.

The primary public routes are under `https://equilibrium.openfusionlab.com/`.
`https://openfusionlab.com/` remains a compatibility alias that redirects the
same path, query and fragment. Live compute uses
`https://api.openfusionlab.com/` and is protected for the initial beta because
exact capacity is finite. Credentials are secrets, never client code or Git
data. A later public-compute mode requires separate capacity/abuse-control
acceptance.

Official deployment references:

- <https://developers.cloudflare.com/pages/get-started/direct-upload/>
- <https://developers.cloudflare.com/pages/configuration/custom-domains/>
- <https://developers.cloudflare.com/fundamentals/api/get-started/create-token/>
- <https://developers.cloudflare.com/web-analytics/about/>

### M15 — independent release qualification

Maps to 45. Risk: critical; detached scientific, security, and UI reviews.

State: `ACTIVE_NEXT`; specification/implementation has not started in M14.

From clean environments, reproduce Kernel/API/browser-consumed golden cases,
third-party GEQDSK compatibility, all import/export round trips, restore/migration
drills, failure truthfulness, campus-host-offline behavior, cross-browser/
accessibility/visual/performance gates, deterministic images/build, asset and
dependency licenses, deployed Pages/Tunnel/auth/headers/TLS/domain, analytics
disclosure and rollback. Publish limitations prominently, including any
surviving QPSI, model-domain or availability restriction.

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
- Python is the sole scientific Kernel. API/serialization/browser transport
  parity is independently accepted; browser code never becomes a second oracle.
- Persistent job/result state lives outside container writable layers and has a
  verified backup/restore/migration path before production.
- Origin compute is not publicly port-forwarded; Tunnel, application auth,
  admission control and truthful offline behavior are mandatory.
- A screenshot cannot validate physics, and passing numbers cannot validate UI.
- No secret enters Git, logs, browser bundles, screenshots, or downloaded cases.
- No DNS record is overwritten without a snapshot, exact diff, verification, and
  rollback path.
