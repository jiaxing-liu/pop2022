# OFL-QA-001 — browser parity and release qualification specification

## Goal

Freeze evidence that the thin browser preserves Python Kernel/service semantics,
works across pinned Chromium, Firefox and WebKit, meets the accepted
accessibility/visual contract and stays inside explicit local performance
budgets before any Cloudflare deployment.

## Context and baseline

- Base ref: `local-data-v1-accepted`, commit
  `9d8f3b945687797c1fb0b9fd010b87d122626a9a`.
- Frozen science: one Python Kernel v1; M6 current-domain certificate; COCOS 3;
  `psi=Phi_p/(2*pi)`; no extra `2*pi`; accepted signs, normalization, array
  order and failure semantics.
- Frozen data: all original checksum entries, Kernel v1 goldens, M12 verified
  data contracts and canonical gfile SHA-256
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Accepted architecture: Cloudflare will later serve static files and tunnel to
  the local API, but all scientific execution remains in one independently
  callable server-side Python Kernel.
- Existing evidence: 63 browser unit tests, 41 deterministic Chromium tests,
  Python-owned semantic goldens and independent GEQDSK readers. M13 closes the
  real qualification gaps; it does not change scientific behavior.

## Scope

In scope:

- complete Python-golden/runtime-schema/browser semantic coverage for every
  Kernel v1 success and named failure projection;
- service-transport parity for capabilities, preview, asynchronous exact and
  exact-GEQDSK envelopes/artifacts, linked transitively to live Python goldens;
- explicit non-square Z-R samples, conventions, signs, units, truth, state,
  provenance, diagnostics and error-code assertions;
- FreeQDSK 0.5.2 and eqdsk 0.8.0 qualification in the release command, including
  the public non-square fixture and current canonical gfile;
- pinned Playwright 1.61.1 Chromium/Firefox/WebKit functional and visual matrix;
- desktop, tablet, mobile and 200-percent-equivalent reflow; keyboard, focus,
  touch, reduced motion, no-script and offline/failure behavior;
- WCAG 2.2 AA-target automated axe checks plus recorded manual semantic,
  keyboard, contrast/hierarchy and screenshot inspection;
- route/code splitting and explicit build/runtime/memory budgets;
- deterministic, machine-readable qualification report and one-command gate;
- detached critical-risk adversarial review, repair and complete acceptance.

Out of scope:

- any Solov'ev, Grad–Shafranov, Green-function, PF-matching, continuation,
  GEQDSK or q-profile algorithm in TypeScript/WebAssembly/browser code;
- changes to frozen physics, current-domain certificate, canonical outputs,
  service authentication or container topology;
- Cloudflare account access, DNS, Pages, Tunnel, production secrets or deploy;
- new selectable scientific cases, public anonymous compute or unrestricted
  free-boundary claims;
- visual redesign for novelty. M13 may repair hierarchy/accessibility and
  loading/performance defects while preserving the accepted design system.

## Requirements and constraints

### Semantic parity ladder

1. `scripts/generate_kernel_goldens.py --check` must regenerate/compare live
   Python semantic projections for capabilities, forward, preview, exact,
   exact-GEQDSK, outside-domain, certificate-mismatch and version-mismatch.
2. Service qualification must compare actual serialized HTTP/job envelopes and
   immutable artifacts to Python-owned projections. Async service machinery may
   use the existing golden-backed child only when the report discloses that live
   Kernel regeneration independently passed in step 1.
3. Browser runtime validators must parse every projection after only explicitly
   transport-owned fields are restored, preserve every semantic leaf, reject
   realistic field/type/order/sign/truth mutations and never infer missing
   physics.
4. Playwright must render response-derived truth and selected scalar/non-square
   samples through actual client code. TypeScript-authored fixtures cannot be
   the sole parity oracle.
5. The report records hashes for inputs, schemas, generated browser contract,
   parity corpus and canonical gfile so a green UI cannot hide source drift.

### Cross-browser matrix

- Exact-pinned Playwright 1.61.1 Chromium/Firefox revisions live in the existing
  project-local `design/.browsers` cache; they are validation tools, not runtime
  dependencies. The downloaded WebKit 26.5 revision cannot launch on the host
  without three system libraries, and project policy forbids changing the host.
  WebKit therefore runs in the official exact-pinned Microsoft Playwright
  `v1.61.1-noble` validation container with the repository mounted read-only
  except for explicit test-output paths.
- A separate qualification config runs the same core journeys in Chromium,
  Firefox and WebKit: public navigation, authentication, preview truth,
  exact/stale/failure/cancel, verified download/import/history and exact-GEQDSK.
- Each engine checks non-square plot orientation, no document overflow, focus
  order, IndexedDB/Web Crypto/download behavior and failure closure.
- Chromium keeps the complete strict existing screenshot suite. Each engine
  additionally freezes one desktop exact/data composition and one mobile
  preview composition under a project-specific baseline; every changed/new
  image is manually inspected.
- No browser may be silently skipped. Missing binary or OS library is a failed
  qualification until installed project-locally or recorded as an external
  blocker; it cannot be called a pass.

### Accessibility and interaction

- Target WCAG 2.2 AA. Axe scans use A/AA tags and fail on every reported
  violation; no broad element exclusion or disabled rule is allowed.
- Manual/equivalent executable checks cover semantic headings/landmarks,
  visible focus, keyboard-only login/controls/download/history, skip link,
  accessible live status, 44 CSS-pixel targets, plot text alternative, 200%
  reflow, reduced motion and non-color truth distinctions.
- Public, preview, exact/data, stale, warning, invalid import and failure states
  are included. Automated axe evidence is explicitly not claimed as complete
  WCAG conformance.

### Performance budgets

Budgets are local qualification thresholds, not internet latency claims. Build
sizes use exact uncompressed and gzip bytes; runtime uses the pinned headless
Chromium/local preview server with warmed browser binary but cold page context.

| Surface | Budget |
|---|---:|
| eagerly referenced bootstrap JavaScript | <= 250 KiB raw and <= 85 KiB gzip |
| cumulative public Home JavaScript | <= 350 KiB raw and <= 110 KiB gzip |
| any single lazy JavaScript chunk | <= 700 KiB raw and <= 160 KiB gzip |
| public Home DOMContentLoaded / FCP | p95 <= 750 / 1000 ms over >= 10 runs |
| control edit to preview request dispatch | p95 <= 250 ms over >= 10 edits |
| preview response to visible newest-state update | p95 <= 750 ms |
| exact admission to queued/running visible state | p95 <= 750 ms |
| cancel request to terminal visible state | <= 2000 ms |
| verified fixture ZIP, strict import or history operation | each <= 2000 ms |
| JS heap after 20 preview updates and one data workflow | <= 128 MiB and growth <= 32 MiB where Chromium exposes precise heap data |

- Public routes must not fetch the standalone scientific response validator,
  D3 plot code, Explorer or M12 data modules.
- Scientific execution time is not disguised as UI performance. The accepted
  measured exact path remains about 110 seconds on the single worker and is
  reported separately; the UI must stay responsive and truthful while queued.
- A budget failure is a failed gate. Thresholds may only change with recorded
  evidence and adversarial review, never merely to turn a red result green.

## Physics/numerical contract

M13 does not alter physics. It transports and falsifies against the frozen
contract:

- Coordinates: right-handed cylindrical `(R,phi,Z)`.
- Flux: `psi=R*A_phi=Phi_p/(2*pi)`, Wb/rad in SI, no extra `2*pi`.
- Fields: `B_R=-(1/R)dpsi/dZ`, `B_Z=(1/R)dpsi/dR`; COCOS 3.
- Sources: `pprime_hat=-a_hat`, `ffprime_hat=-b_hat`,
  `Jphi_hat=-a_hat*R_hat-b_hat/R_hat`.
- Array axes: internal `[Z,R]`, shape `(NZ,NR)`; GEQDSK PSIRZ has R fastest.
- Exact success alone is an equilibrium/export authority; preview/import/stale,
  failed, interrupted, timed-out and cancelled states never are.
- Independent path A: live Python golden regeneration and Python tests.
- Independent path B: browser runtime semantic leaf comparison plus ten
  asymmetric non-square samples, with service serialization and third-party
  GEQDSK readers as separate boundaries.

Any convention, sign, `2*pi`, COCOS, current or R/Z mismatch is Critical and
must not be auto-repaired in the browser.

## Design contract

- Reuse accepted Instrument Sans/JetBrains Mono, tokens, panels, status
  hierarchy, controls and scientific chart language. No generic dashboard
  redesign or decorative scientific chrome.
- Required states: public/loading/no-script; login/failure; preview
  pending/success/warning/failure; exact queued/running/cancel/success/stale/
  non-converged/timed-out/interrupted; manifest verifying/tampered; package
  downloading/cancelled; import invalid/verified; history empty/populated/
  unavailable; GEQDSK queued/success/failure.
- Viewports: 1440x1024, 1024x1366, 390x844 and 640x512 reflow representing a
  1280 CSS-pixel layout at 200% zoom.
- Every numerical truth remains readable without hover, and long scientific
  values/identities cannot cause page overflow.
- Visual acceptance combines strict pinned snapshots, image inspection,
  hierarchy/spacing/type/color review and functional/a11y evidence. Pixel
  similarity alone is insufficient.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source |
|---|---|---|---|
| `openfusionlab-delivery` | used | Mandatory specification/review/repair/acceptance gates. | repository skill |
| Playwright projects | used | Official multi-engine, screenshot, keyboard and performance instrumentation; host Chromium/Firefox plus official pinned container WebKit avoids system modification. | `@playwright/test` 1.61.1 and `mcr.microsoft.com/playwright:v1.61.1-noble`, Microsoft |
| axe-core | used | Automated accessibility detection combined with manual review. | 4.12.1, npm/Deque, dev-only |
| FreeQDSK / eqdsk | used | Independent GEQDSK readers already accepted in the project venv. | 0.5.2 / 0.8.0, PyPI |
| Figma/Opendesign | unavailable | No callable Figma or trusted exact Opendesign capability is exposed in this session; accepted code-native design is reviewed directly. | not installed/callable |
| `imagegen` | skipped | No new raster illustration is needed; scientific visuals must derive from Kernel responses. | system skill |
| Lighthouse | skipped | Playwright/Performance APIs give deterministic task-specific budgets without another browser/runtime dependency. | not installed |

Official Playwright project, browser, accessibility and snapshot guidance is
the external method source; the repository-pinned version and local evidence
remain authoritative for reproduction.

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| shared Python/TS fixture error | false parity | live golden regeneration, semantic leaf equality, realistic mutations and service boundary |
| R/Z transpose hidden by summaries | false plot | rectangular 131x129 grid and ten asymmetric indexed samples |
| engine-specific Web Crypto/IndexedDB/download defect | lost/corrupt data | same cross-browser verified-data journey and byte/hash checks; official pinned WebKit container |
| visual snapshots pass but semantics fail | misleading science | scalar/tree parity and truth assertions precede screenshots |
| accessibility automation blind spot | unusable UI | axe plus keyboard/reflow/semantic/manual review |
| timing flake or budget laundering | false performance claim | >=10 samples, p95/max evidence, fixed local environment, immutable budget file |
| bundle split breaks CSP/offline error path | blank app | production CSP build and boot/offline/no-script tests |
| browser qualification adds second Kernel | maintenance/science divergence | architecture checker and forbidden-dependency mutation tests |

## Done when

- [ ] Spec gate passes before product edits.
- [ ] All eight Python semantic goldens are regenerated/checked live and every
      semantic leaf is consumed by the runtime validator/parity suite.
- [ ] Service and browser parity report is machine-readable, hash-bound and
      explicitly distinguishes live Kernel, golden-backed async transport and
      browser presentation evidence.
- [ ] FreeQDSK and eqdsk canonical/external-fixture tests pass in the release
      qualification command.
- [ ] Chromium, Firefox and WebKit core matrices pass with zero silent skips.
- [ ] Strict Chromium and project-specific cross-browser visual baselines pass
      and all new/changed images are manually inspected.
- [ ] WCAG A/AA axe scans report zero violation in all required states; keyboard,
      focus, touch, reduced-motion and 200% reflow checks pass.
- [ ] Build/runtime/memory report meets every frozen budget and route loading
      proves public pages do not fetch scientific/Explorer chunks.
- [ ] Unit, property/mutation, service, browser, GEQDSK, architecture, checksum,
      gfile and complete repository tests pass.
- [ ] Detached critical-risk review attacks scientific parity, shared oracles,
      cross-browser skips, visual truth, accessibility and performance budgets.
- [ ] Every Critical/Major finding is fixed with a regression and re-reviewed.
- [ ] M13 is merged/tagged only after acceptance; M14 Cloudflare work has not
      begun.

## Decisions needed

None. The scientific and deployment architectures are already frozen. A
missing browser OS dependency is an environment task, not permission to reduce
the three-engine acceptance matrix.
