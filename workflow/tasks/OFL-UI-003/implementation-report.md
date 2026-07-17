# OFL-UI-003 — implementation report

## Implemented outcome

The browser now represents every qualified user-useful capability found in the
Kernel/service audit. Target shape exposes bounded matching-point count and
validated `eta`, complete geometry and PF controls, plasma/PF/total flux views,
and the solver's matrix, residual, geometry, source, grid and timing evidence.
Current response exposes its complete observables/diagnostics and optional
Kernel-owned response Jacobian: implicit and finite-difference derivatives,
Richardson errors, analytic masks, steps, trust radii and validation evidence
are all visible and included in a presentation CSV.

Target experimental GEQDSK no longer hides one demonstration scale. Users may
select explicit `(R0, B_ref)` or `(R0, signed target Ip)` input, then set the
pressure reference, normalized non-square grid and optional physical limiter.
The Python Kernel alone resolves the full configuration, derives `B_ref` for
target-current mode, recalculates/integrates `CURRENT`, validates profiles/Q/
readers/order and returns all submitted, derived and calculated SI data plus
integrity-bound artifacts. It remains a fixed-boundary research export with
`production_ready=false`.

The detached attack found rank-deficient mirrored `M=N_groups` sampling. The
published minimum is therefore `2*N_groups` for mirrored shared-current cases
and `N_groups` for the independent asymmetric case. Physical exports populate
the existing coil-current CSV with SI amperes; ordinary normalized exports keep
that optional column blank.

The complete public/protected application is available under canonical English
and Simplified Chinese routes. Locale changes presentation only and cannot enter
scientific request identity or downloadable files.

## Traceability

| Requirement | Implementation | Independent evidence |
|---|---|---|
| Kernel/UI capability parity | `docs/KERNEL_UI_CAPABILITY_MATRIX.md`, target/response/result components | contract, unit and browser field/state assertions |
| Multi-point matching | target contract 1.2, service reconstruction, bounded count/eta controls | M=N and M>N method/shape/rank/residual tests; 50-point browser request |
| Complete diagnostics | expanded Kernel response schema and result disclosures | strict generated-schema tests and mock/real result checks |
| Two physical scale modes | `solver/kernel/physical_export.py`, `PhysicalExportPanel.tsx` | real mode-A/mode-B Kernel builds and current cross-checks |
| Fail-closed artifact identity | Kernel/service request and resolved-config hashes | missing/extra/wrong-provenance mutations and manifest tests |
| Bilingual application | React Intl provider and exact-key catalogs | FormatJS compile, path tests, cross-locale request equality and screenshots |
| Responsive/accessibility | repository tokens/CJK fallbacks/progressive disclosures | axe, keyboard, overflow and four-viewport English/Chinese evidence |
| One maintainable Kernel | React remains transport/rendering only | `check_single_kernel_architecture.py` |

## Principal files

- `solver/kernel/physical_export.py` and Kernel contracts/backend/schema:
  compact scale resolution, strict provenance and complete physical diagnostics.
- `service/design.py`, `service/artifacts.py`, `service/worker.py`: versioned
  target numerics/export admission and parent/child publication binding.
- `web/src/i18n/`, `web/src/app/App.tsx`: URL-owned locale and presentation-
  only catalogs.
- `web/src/explorer/TargetDesignPage.tsx` and `PhysicalExportPanel.tsx`: matching,
  geometry, flux, diagnostics, scale/profile/grid/limiter inputs and artifacts.
- `web/src/explorer/ExplorerPage.tsx`: complete response evidence and opt-in
  Jacobian.
- Generated JSON Schema/TypeScript contract mirrors and Python/web/browser
  regression tests.

## Design evidence

Figma file `hRIocs0wLUjkz3LbghgbLH` records the task composition. The session
could create the file, but the Figma Starter-plan MCP call limit prevented
further canvas writes. Repository design tokens, implemented code and manually
inspected deterministic Playwright screenshots are therefore the authoritative
pixel-level evidence. No raster artwork or duplicate browser solver was useful.

## Physics and integrity boundary

- COCOS 3, `psi=Phi_p/(2*pi)`, Wb/rad, field/current/F/q signs,
  normalization, `(NZ,NR)` arrays, R-fastest GEQDSK and Q boundary policy are
  unchanged.
- Target-current mode is a dimensional scale constraint; it does not override
  `CURRENT` or alter the normalized equilibrium.
- More matching rows improve surface sampling but do not claim to cure response-
  column dependence. Rank and condition remain explicit gates/diagnostics.
- Original POP files, the accepted Kernel 1.0.0 reference corpus and the
  canonical gfile are outside the change set. Kernel 1.1.0 has an additive
  versioned corpus in `reference/expected_outputs/kernel_v1_1_0/`; no accepted
  golden was rewritten.

## Verification handoff

Final command counts, durations, implementation/fix commits, source checksums,
canonical gfile hash, deployment bundle and live journeys are frozen in the
acceptance record after detached review. Review must treat passing tests as
attack targets and inspect locale invariance, all hidden/visible fields,
matching boundaries, mode-B signs/current derivation, provenance, stale result
publication, non-square order, mobile CJK layout and single-Kernel separation.
