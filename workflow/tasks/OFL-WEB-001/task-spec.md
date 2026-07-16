# OFL-WEB-001 — API-driven public site and Equilibrium Explorer specification

## Goal

Deliver a production static web application that explains OpenFusionLab publicly
and lets an authenticated owner edit the seven qualified PF current groups,
obtain an explicitly non-equilibrium preview, submit/cancel an asynchronous exact
solve, and inspect only the result returned by the accepted local Python Kernel.

## Context and baseline

- Base branch/ref: `24863d581f999ecf524f5509be9c061609cca270`
  (`product-design-v1-accepted`).
- Frozen artifacts/conventions: Stage 1/2/2.5, external GEQDSK validation, the
  M6 supported-current certificate, Kernel contract v1, M9 service contract,
  M10 product/design contract, COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi`,
  `(NZ,NR)` internal arrays, and R-fastest GEQDSK serialization.
- Source evidence: `design/PRODUCT_CONTRACT.md`, `design/tokens/`,
  `reference/contracts/kernel/v1/`,
  `reference/expected_outputs/supported_current_domain.json`,
  `docs/LOCAL_SERVICE_API.md`, and M10 deterministic compositions.
- Dependencies on prior milestones: one transport-neutral Python Kernel, one
  local FastAPI/worker service, the content-addressed exact anchor, and the
  single qualified `symmetric_baseline` case.

## Scope

In scope:

- A single Vite/React/TypeScript static client under `web/`, with public Home,
  Model, Guide, and Formats routes plus Login and protected Explorer routes.
- A typed, runtime-validated API adapter for the accepted M9 authentication,
  capability, preview, exact-job, polling, cancellation, and logout endpoints.
- A versioned service capability extension that exposes only immutable product
  metadata required to construct qualified requests; it is read from and
  checked against accepted repository records at API startup and contains no
  scientific algorithm.
- Seven signed total-current controls, explicit normalized units, baseline and
  delta values, coupled ellipsoidal-domain validation, reset, and no clipping.
- Debounced synchronous preview with abort/stale-response rejection and
  `Frozen-source preview` plus `Not an equilibrium` truth labels.
- Asynchronous exact solve admission with a cryptographically random idempotency
  key, bounded visibility-aware polling, cancellation, terminal-state handling,
  and explicit retained-prior-result provenance.
- Rendering returned scalar grids, authoritative returned boundary/LCFS,
  magnetic axis, X points, diagnostics, conventions, warnings, request/result
  identity, and export eligibility. Display isolines may be derived from the
  returned scalar grid solely for visualization; they never select topology,
  LCFS, critical points, validity, or success.
- M10 design tokens/components adapted into production source, WCAG 2.2 AA
  semantics, responsive behavior, deterministic browser evidence, and
  documentation of the thin-client boundary.

Out of scope:

- Any browser implementation of the Solov'ev basis, Grad-Shafranov solve,
  Green function, plasma-current integration, PF matching, continuation,
  topology classification, q profile, SI conversion, or GEQDSK writer.
- Scientific JSON/CSV/NPZ/PNG/GEQDSK/ZIP downloads, case import, IndexedDB
  history, or result restoration; these are M12.
- Full Kernel-to-browser golden parity, Firefox/WebKit qualification, manual
  mobile-device acceptance, and performance budgets; these are M13.
- Cloudflare Pages, DNS, Tunnel, production secrets, analytics, backups, or
  deployment; these are M14–M15.
- Additional interactive cases, changed qualified current ranges, changed
  physics, a second Kernel, a browser solver, or modifications to original POP
  sources and accepted reference output.

## Requirements and constraints

- The browser must never infer equilibrium truth. It displays the Kernel
  `truth`, `success`, `status`, `warnings`, and errors after runtime schema
  validation and fails closed on version/schema mismatch.
- Authentication cookies remain HttpOnly service cookies; CSRF values live only
  in memory. Credentials, CSRF tokens, passwords, `.env` contents, responses,
  and request bodies are never logged or persisted by the client.
- All API fetches use `credentials: include`, an explicitly configured API
  origin, JSON content type where applicable, and structured, user-visible
  errors. Production configuration accepts an HTTPS origin only.
- Preview requests are debounced; each request has a unique request ID and input
  revision. Abort and response-identity checks prevent an old response from
  replacing newer input or an exact result.
- Exact jobs use `crypto.randomUUID()`-based printable idempotency keys. Polling
  is bounded and backs off while the tab is hidden. Cancellation is explicit;
  terminal failure cannot silently restore or relabel preview/prior success.
- The client constructs requests only for `symmetric_baseline` and only from
  service-provided accepted domain metadata. The normalized coupled norm must be
  finite and no larger than `0.02`; invalid/out-of-domain input blocks preview
  and exact submission without clipping.
- Current inputs show signed total `I_hat`, signed delta from baseline, and the
  published per-group scale. A polarity key derives from the numeric sign, not
  from a duplicated label.
- Grids are interpreted exactly as `shape=(NZ,NR)`, `axis_order=[Z,R]`. Tests use
  a deliberately asymmetric non-square grid and at least ten indexed values to
  catch transpose/reversal. R is horizontal, Z is vertical, and physical aspect
  is equal.
- Display contours are labelled visual isolines. The boundary/LCFS overlay and
  critical points come only from response fields. Display-contour failure may
  remove those isolines but cannot change scientific state.
- Preview can never expose equilibrium export. Exact export controls remain
  visibly deferred/blocked in M11 even if the response says eligible; M12 will
  bind actual artifact downloads to a visible result ID and manifest.
- Loading, no-script, login failure, expired session, API offline, version
  mismatch, invalid input, preview warning/failure, queue limit, queued, running,
  cancelling, cancelled, timed out, interrupted, exact failure, exact warning,
  exact success, stale result, and copy failure have explicit accessible states.
- A prior qualified result remains visible only with a textual stale/prior label
  while input or job state no longer matches it. Attempt diagnostics and prior
  result diagnostics must not share an unlabeled panel.
- No runtime request may fetch fonts, images, scripts, analytics, or assets from
  a third-party origin. Production build output is deterministic from pinned
  project dependencies.
- Dependency records must include package/version/source/license/runtime scope.
  Browser dependencies cannot become Python scientific runtime dependencies.

## Physics/numerical contract

This task changes no physical or numerical algorithm. It transports and renders
the frozen contract without reinterpretation.

- Governing definitions and assumptions: unchanged one-Python-Kernel model;
  preview is frozen-source superposition and exact is the qualified
  `solovev_free_boundary_fixed_ip_paxis` model.
- Units and normalization: display the returned normalized quantities exactly;
  `R_hat=R/R0`, `Z_hat=Z/R0`, `psi_hat=psi/(R0^2 B0)`, and
  `I_hat=mu0 I/(R0 B0)`. M11 performs no SI conversion.
- Coordinate/flux/current/field signs and COCOS: COCOS 3 and all Kernel-returned
  conventions are displayed verbatim; signed currents remain signed.
- `2*pi` convention: `psi=Phi_p/(2*pi)` and no additional `2*pi` anywhere in
  client transport or display.
- Array axes and ordering: internal response matrices are `(NZ,NR)` with Z outer
  and R inner; web flattening is `value[zIndex][rIndex]` and is never GEQDSK
  flattening.
- Success and failure semantics: only schema-valid `success=true`,
  `truth.is_equilibrium=true` exact responses may be styled exact. All other
  outcomes are non-equilibrium, pending, stale, or failed as appropriate.
- Independent validation path A: validate real Python-generated Kernel golden
  responses against the Python-owned JSON Schema in Node, then compare at least
  ten non-square grid coordinates and all truth/convention fields.
- Independent validation path B: Playwright intercepts the actual HTTP contract,
  injects response reordering, version/sign/order mutations and job failures,
  and checks the rendered DOM/SVG and state machine rather than production helper
  return values.

## Design contract

- User journeys: learn publicly; authenticate; load accepted zero-delta preview;
  edit signed currents; inspect non-equilibrium preview; request/cancel exact;
  inspect qualified exact or explicit failure; reset/retry/logout.
- Design-system source and tokens: M10 `design/tokens/tokens.json`, locally
  packaged Instrument Sans/JetBrains Mono, and the accepted product/chart truth
  grammar. Production CSS consumes generated custom properties and may not
  silently redefine semantic roles.
- Required component/data states: all states listed under requirements, plus
  pristine/edited controls, focus/invalid/read-only fields, plot loading/empty,
  warning details, result ID copy, and retained-prior evidence.
- Target viewports and zoom: 1440x1024 desktop, 1024x1366 tablet, 390x844 mobile,
  and 720x900 representing 200-percent reflow; no document-level horizontal
  scroll and no hover-only truth.
- WCAG target and keyboard behavior: WCAG 2.2 AA target, skip link, landmarks,
  logical focus, visible focus, 44px targets, labelled inputs/status/live regions,
  reduced motion, non-color plot cues, full keyboard operation, and a textual
  plot summary.
- Visual and aesthetic validation: pinned Chromium functional and screenshot
  evidence, axe smoke checks, deterministic viewports/data/time, overflow and
  contrast checks, manual hierarchy/rhythm/density inspection, and detached
  adversarial comparison with the accepted M10 compositions.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Enforces specification, implementation, detached review, repair, and acceptance gates. | repository skill |
| Official Figma skills | unavailable | Installed previously, but no Figma MCP is callable in this session; no Figma artifact is claimed. | `openai/skills` commit recorded by M10 |
| Opendesign | unavailable | No trusted exact package or callable capability exists in the session. | not installed |
| React + TypeScript | used | Reducer-driven UI and generated transport types without scientific algorithms. | project-local npm, exact pin recorded at implementation |
| Vite | used | Static production build with local assets and explicit environment configuration. | project-local npm, exact pin recorded at implementation |
| Ajv | used | Runtime validation of the Python-owned JSON Schema before any result is rendered. | project-local npm, exact pin recorded at implementation |
| D3 contour | used | Display-only marching-squares isolines from returned grids; never topology/LCFS truth. | project-local npm, exact pin recorded at implementation |
| Vitest + Testing Library | used | Reducer, domain-validation, adapter, schema, and component mutation tests. | project-local development dependency |
| Playwright + axe-core | used | Real-browser state, responsive, keyboard, accessibility, and deterministic screenshot evidence. | reuse M10-pinned local renderer where compatible |
| imagegen | skipped | No raster asset is needed; scientific charts and interface primitives must remain code-native and auditable. | built-in skill |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Browser silently becomes a second solver | Divergent physics and unmaintainable corrections | Architecture checker, dependency/import audit, no scientific functions, display-only contour isolation, Python golden transport tests |
| Stale async response looks current | User trusts a result for different currents | Revision/request/state IDs, abort, reducer guards, deliberate response-reordering tests |
| Transposed or mirrored flux grid | Convincing but false geometry | Non-square asymmetric fixture, ten point checks, explicit R/Z transform tests, screenshot mutation |
| Preview styled as equilibrium | False scientific claim/export | Schema truth gate, invariant UI copy, mutation tests for truth/export combinations |
| API/session/token leakage | Credential compromise | HttpOnly cookie contract, in-memory CSRF, redaction/log audit, no storage, CSP-ready no-third-party build |
| Exact job duplicate or orphan state | Wasted 110-second solve or misleading UI | cryptographic idempotency, bounded polling, cancellation state machine, reload/session-expiry behavior |
| Unsupported currents submitted | Unqualified physics | accepted coupled-domain metadata from API, finite validation, no clipping, boundary/outside mutations |
| Attractive UI hides failures/units | Unsafe interpretation | M10 truth hierarchy, all-state screenshots, keyboard/axe/overflow tests, detached scientific-truth review |

## Done when

- [ ] `web/` builds a deterministic static bundle and serves all six routes with
  no runtime third-party requests or embedded secrets.
- [ ] Public routes reproduce the accepted information architecture and make
  model assumptions, COCOS 3, experimental scope, and format limitations clear.
- [ ] Login/session/logout work through the M9 cookie/CSRF contract; expired or
  offline sessions never leave Explorer looking authenticated.
- [ ] Capability metadata is validated at service startup and by the browser;
  drift from the accepted certificate/anchor/group ordering fails closed.
- [ ] Zero-delta preview loads after authentication and every preview remains
  labelled non-equilibrium with export blocked.
- [ ] Seven current controls show total, delta, normalized unit, sign, baseline,
  and allowed coupled norm; boundary input is accepted and outside input is
  rejected without clipping.
- [ ] Rapid edits and deliberately reordered preview responses cannot overwrite
  newer input or an exact result.
- [ ] Exact submit/poll/cancel/success/warning/failure states are reachable and
  old results remain explicitly stale/prior rather than current.
- [ ] The plot uses response `(NZ,NR)` data with correct R/Z direction and equal
  aspect; returned boundary/LCFS/axis/X points match at least ten independent
  non-square fixture coordinates.
- [ ] Diagnostics expose result/state identity, current attempt versus retained
  prior provenance, residuals, warnings, qualification, versions, COCOS and
  array order without hiding units/signs.
- [ ] Vitest, contract/golden checks, Playwright state/keyboard/axe/responsive
  tests, deterministic screenshot capture, single-Kernel architecture check,
  Python service tests, original checksums, and canonical gfile checksum pass.
- [ ] Detached adversarial review has zero open Critical/Major findings, every
  blocking repair has a regression, and M12–M15 work has not begun.

## Decisions needed

None. The owner already selected one maintainable Python Kernel with a thin
browser and local container service; this task makes no physical choice.
