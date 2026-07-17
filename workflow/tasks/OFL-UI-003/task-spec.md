# OFL-UI-003 — Kernel capability parity, bilingual UI, and explicit GEQDSK scales

## Goal

Expose every already-implemented, scientifically qualified Kernel capability that is useful to an end user, add complete English and Simplified Chinese routing/content, and replace the target-design demonstration-only GEQDSK switch with two explicit physical-scale input modes. Preserve the single Python Kernel and every frozen physical convention.

## Baseline and context

- Base ref: `db5e5d53530f9b7dd0c7ab6341eae2ececeec31f` on `main`.
- The deployed architecture remains a thin static React client, a local containerized service, and one Python scientific Kernel.
- Existing target design supports four tracked cases, editable shape constraints and PF locations, but hides qualified numerical controls and hard-codes one demonstration SI scale.
- Existing response mode computes more observables, diagnostics, and an optional response Jacobian than the interface displays.
- Frozen conventions are COCOS 3, `psi=R*A_phi=Phi_p/(2*pi)`, no extra `2*pi`, `(NZ,NR)` arrays, R-fastest GEQDSK order, signed currents, `-dp/dpsi=a`, `-F*dF/dpsi=b`, and `Jphi=-aR-b/R`.

## Scope in

- Audit Kernel, service, artifacts and UI; classify every existing capability as editable, bounded expert, read-only diagnostic, internal-only, or unqualified.
- Publish and expose target-design matching-point count and matching-surface `eta` within tested ranges; display solve method, matrix shape/rank/condition, singular values, matching residuals, dense hold-out error and current norm.
- Display complete forward geometry, source/current, grid, decomposition, timing and warning diagnostics already produced by the Kernel.
- Expose response-mode observables and diagnostics already returned by preview/exact results, plus an opt-in local response Jacobian and local CSV download.
- Add target-design experimental GEQDSK scale mode A (`R0` plus `B_ref`) and mode B (`R0` plus signed target plasma current, deriving positive `B_ref` from the solved normalized current).
- Publish bounded GEQDSK profile/grid/limiter inputs, frozen conventions, resolved physical config/hash, SI scale summary, normalized and ampere PF currents, calculated current, profiles/Q/grid status, warnings and artifacts.
- Add URL-addressable English and Simplified Chinese with React Intl/FormatJS, locale-preserving navigation, localized stable error codes, correct `lang`, CJK fallbacks and locale-independent numerical/scientific files.
- Add responsive desktop/mobile UI, deterministic screenshots, accessibility checks, unit/API/kernel/schema/golden/e2e tests, Figma evidence, deployment and live verification.

## Scope out

- No second scientific implementation in JavaScript, TypeScript or WebAssembly; the browser remains presentation and transport only.
- No free-boundary expansion, reverse-LCFS development, new equilibrium model, registration system, server database product or change to the self-hosted architecture.
- No user control for physical sign conventions, COCOS, `2*pi`, Green regularization, convergence/failure thresholds, Q integration tolerances or unqualified regularization/weighting algorithms.
- No silent override of computed `CURRENT`, no arbitrary QPSI, no production-ready claim for target-design fixed-boundary GEQDSK.
- No modification of original POP sources, accepted reference outputs, canonical gfile or checksum baseline.

## Functional contract

### Target-design numerics

- `matching_point_count` is an integer from the preset-published qualified minimum through 200. The minimum is `2*N_groups` for mirrored shared-current presets and `N_groups` for independent asymmetric presets; recommended values are 14, 28, 50, 100, 140 and 200, with each preset retaining its tracked default.
- `matching_eta` is selected from the validated set `1e-6, 1e-5, 1e-4, 1e-3, 1e-2`; the preset default remains `1e-6`.
- Matching remains `arclength_full`. The independent asymmetric square system uses the existing direct solve; qualified overdetermined systems use the existing SVD least-squares path. Mirrored `M=N_groups` sampling is excluded because the full-surface upper/lower pairing is rank deficient. More points do not claim to cure intrinsic ill-conditioning.
- Kernel-owned grids, quadrature, epsilon, contour/ray counts and solver thresholds remain immutable and are shown in an advanced read-only disclosure.

### Target-design GEQDSK scales

- Mode A accepts positive `reference_major_radius_m` and positive `reference_magnetic_field_t`.
- Mode B accepts positive `reference_major_radius_m` and a nonzero signed target `CURRENT`; after the normalized equilibrium solves, the Kernel derives `B_ref = mu0*target_Ip/(R0*Ip_hat)`. A sign mismatch or nonpositive/nonfinite field fails explicitly.
- Both modes resolve one complete `PhysicalConfigV1` inside the Python Kernel. `CURRENT` is always recalculated from `Jphi`; mode B is a scale constraint, never a field override.
- `RCENTR`, `BCENTR`, pressure reference/value/policy, F reference/value/branch, normalized output-grid bounds/resolution, and optional normalized limiter points are explicit. COCOS, flux/2pi convention, current sign, toroidal sign, Q settings and validation thresholds remain frozen.
- The response includes the submitted scale mode, resolved config/hash, length/field/flux/pressure/F/current scales, target and calculated current, PF currents in normalized and ampere units, GEQDSK scalar/profile/Q/grid validation status and limitations.
- Target-design files remain `production_ready=false`, `free_boundary_qualified=false`, and `numerically_validated_forward_only`.

### Internationalization

- Canonical routes are `/en/...` and `/zh-Hans/...`. A legacy unprefixed route redirects using stored preference then browser language, with English fallback.
- Switching locale preserves the current route/query. `document.documentElement.lang` and navigation/link destinations update atomically.
- Message IDs and stable API error codes are source-language neutral. Raw Kernel diagnostics remain available as technical detail.
- Locale changes formatting only; request JSON, hashes, artifact contents, GEQDSK, CSV and scientific signs/units never change.

## Design contract

- Preserve the accepted calm precision-instrument visual system and plot-first hierarchy.
- Add an advanced numerical section, a two-tab physical-scale builder, a resolved-scale summary, a diagnostic matrix/fit section, and a bilingual language switch without turning the page into a generic settings dashboard.
- Required states: export off, mode A valid/invalid, mode B valid/sign-mismatch, square/overdetermined matching, warning/failure, job active/cancelled, stale retained result, Jacobian loading/success/failure, English and Chinese long labels.
- Viewports: 1440x1024, 1024x1366, 390x844 and 720x900 reflow; no horizontal document overflow.
- Accessibility: WCAG 2.2 AA target, keyboard-operable tabs/disclosures/inputs, visible focus, 44px primary targets, non-color status cues, explicit labels/units/ranges and screen-reader plot/status summaries.
- Figma file `hRIocs0wLUjkz3LbghgbLH` records the new control/state compositions; repository tokens, code and browser screenshots remain authoritative.

## Independent validation

- Kernel/API path: strict Python contract parsing, service reconstruction, config hashing, artifact verification, GEQDSK reader/validator and numerical regression tests.
- UI path: TypeScript contract validation, unit tests, browser golden parity, Playwright interaction/accessibility/responsive tests, and raw artifact re-import/hash checks.
- Adversarial path: detached review attacks sign/2pi/COCOS drift, target-current scaling, request/result identity, array order, hidden defaults, localization leakage, stale results, unsafe controls, numerical conditioning claims and mobile disclosure.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| More matching points marketed as a conditioning cure | false numerical claim | show matrix diagnostics and explanatory plateau; no regularization claim |
| Target-current mode silently overrides CURRENT | invalid GEQDSK | derive scale from normalized integrated current, then rebuild and cross-check calculated current |
| Editable signs create inconsistent COCOS | wrong fields/q/current | signs and COCOS are frozen, visible and tested |
| Locale changes payload or hashes | nondeterministic science | translate only presentation strings; parity tests compare cross-locale requests/artifacts |
| Advanced controls overwhelm the primary task | poor usability | safe defaults, progressive disclosure, grouped summaries and mobile invariants |
| Dynamic export identity bypasses artifact checks | wrong artifact attached | bind request-scale hash and resolved-config hash through Kernel provenance and service publication |
| Frontend duplicates Kernel logic | maintenance drift | only input validation/presentation in React; scale derivation and science stay in Python |

## Capabilities considered

| Capability | Decision | Reason |
|---|---|---|
| `openfusionlab-delivery` repository skill | used | Required gated implementation-review-fix-acceptance workflow |
| Figma plugin (`figma-create-new-file`, `figma-use`, `figma-generate-design`) | used | Design and reconcile bilingual complex control states; file key recorded above |
| React Intl / FormatJS | used | Maintained ICU-message provider, extraction/verification and TypeScript support |
| Existing Python Kernel/GEQDSK modules | used | Preserve one independently validated scientific implementation |
| Playwright and axe-core | used | Browser interaction, reflow, localization and accessibility evidence |
| Opendesign | unavailable | No callable trusted capability is present; Figma plus repository design tokens are used |
| imagegen | skipped | No raster illustration is needed for a code-native scientific instrument |
| Browser scientific port/WASM | skipped | Would create a second Kernel and violate the selected deployment architecture |

## Done when

- Capability matrix covers all Kernel/service/UI features with an explicit disposition and no safe qualified user capability is silently hidden.
- Target shape exposes validated matching-point/eta controls and complete numerical diagnostics without changing frozen defaults.
- Both physical-scale modes generate internally validated experimental gfiles and display all submitted, derived and calculated SI quantities.
- English and Simplified Chinese routes cover every public/protected page, status, validation and artifact action; cross-locale requests and files are identical.
- Response mode displays its complete observable/diagnostic contract and can opt into/export the existing response Jacobian.
- Strict contracts, artifact identity, generated TypeScript/schema files, API docs and UI docs are updated and tested.
- Desktop/mobile/200-percent reflow, keyboard, accessibility and deterministic screenshot evidence pass.
- Detached adversarial review has no open Critical/Major finding; each repair has a regression test.
- Original-source checksums and canonical gfile hash are unchanged; live deployment at `equilibrium.openfusionlab.com` passes English and Chinese smoke tests.

## Decisions needed

None. The two scale modes, frozen signs/conventions, single Python Kernel and bounded numerical controls were agreed before implementation.
