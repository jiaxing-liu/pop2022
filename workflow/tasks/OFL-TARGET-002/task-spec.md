# OFL-TARGET-002 — target-design identity repair and experimental artifacts specification

## Goal

Make the up-down asymmetric target preset and every other published preset survive
canonical service storage, then provide verified target-result downloads including
PF currents and an explicitly requested experimental GEQDSK without changing the
frozen physical interpretation or production qualification boundary.

## Context and baseline

- Base ref: `26ba7e602cfaa489c71e5613544431bad8c799ee` on `main`.
- The actual asymmetric Python computation succeeds with two X points, fourteen
  independent current groups and a PF matching condition number of about
  `1.16e10`. That exceeds the configured warning threshold but remains below the
  configured failure threshold; it is not the observed browser failure.
- The observed failure is transport identity logic: canonical JSON sorts object
  keys, while the browser compares `pf_currents_hat` enumeration order with the
  preset list positionally. Group membership is identical but insertion order is
  not a physical invariant.
- Existing forward bundles already include `coil_currents.csv`, coefficients,
  LCFS, matching surfaces/points, flux-grid CSV/NPZ and a PNG. The accepted
  artifact API already verifies SHA-256 before browser save.
- The generic Stage-2.5 GEQDSK builder performs q-profile, current, profile,
  fixed-width, reader/writer and boundary checks, but intentionally returns
  `production_ready=false`; only the certificate-bound exact-current operation
  may produce production-qualified GEQDSK.

## Scope

In scope:

- compare PF group identity as a unique exact set, independent of JSON order;
- preserve preset order only as a presentation order;
- add canonicalized asymmetric service/browser regressions and solve all four
  tracked presets through the real Python Kernel;
- make `coil_currents.csv` and the experimental gfile prominent while retaining
  the complete descriptor-bound artifact list;
- add an opt-in experimental GEQDSK control, disabled by default;
- publish one complete demonstration SI configuration in the target capability,
  bind its canonical SHA-256 into every opted-in compact request, and reconstruct
  the full Kernel request only on the server;
- atomically generate `experimental_geqdsk/gfile`, its metadata sidecar and its
  physical component NPZ when requested;
- explain condition number, added run time, SI scale and qualification limits in
  the target page.

Out of scope:

- changing the Solov'ev, Green-function or PF-matching algorithms;
- changing COCOS, signs, `2*pi`, normalization, QPSI policy, current direction,
  the exact-current GEQDSK path or the canonical Stage-2.5 gfile;
- claiming generic target files are production-ready or free-boundary-qualified;
- registration, a second scientific Kernel, browser scientific computation,
  reverse LCFS/free-boundary expansion, redesign, or M15 work.

## Requirements and constraints

1. The compact target contract is versioned `1.1.0`; it contains `design` and an
   exact `export` object with `experimental_geqdsk` and
   `physical_config_sha256`. False uses `null`; true requires the capability hash.
2. The capability publishes the complete physical configuration plus its
   canonical SHA-256, `production_ready=false`, `requested_by_default=false`,
   a measured runtime range and named Q/provenance limitations. There is no
   hidden physical default.
3. The Kernel v1 forward payload accepts the physical configuration only as an
   optional additive field. Old forward callers remain valid.
4. A requested GEQDSK is built from the exact `ForwardEquilibrium` object already
   being returned. It must pass build, profile, current, q, project-reader
   round-trip, and independent fixed-width checks before the artifact bundle is
   published.
5. If requested export validation fails, the operation fails atomically and no
   new result/artifact identity is published. An old result remains visibly
   stale and cannot be downloaded as the new solve.
6. Forward truth remains `is_equilibrium=true`,
   `geqdsk_export_allowed=false`, and
   `qualification_status=numerically_validated_forward_only`. The gfile path,
   metadata and UI all say experimental/non-production.
7. Browser result validation requires exact unique group membership and count,
   not enumeration order. Missing, extra or duplicate identities fail closed.
8. Every download continues through the authenticated artifact endpoint and is
   verified against the response descriptor by byte count and SHA-256.

## Physics/numerical contract

- Governing model: unchanged fixed-boundary Solov'ev analytic plasma matched to
  filament PF coils through the verified Green-function workflow.
- Units and normalization: `R=R0 R_hat`, `Z=R0 Z_hat`,
  `psi=R0^2 B0 psi_hat`; the demonstration export uses explicit `R0=1.7 m`,
  `B0=3.2 T`, `RCENTR=1.7 m`, `BCENTR=3.2 T`.
- Signs/COCOS: COCOS 3; `psi=Phi_p/(2*pi)`, `BR=-(1/R)dpsi/dZ`,
  `BZ=(1/R)dpsi/dR`, `Jphi=-aR-b/R`, positive `F/Bphi`, negative plasma
  `CURRENT`, positive `QPSI` for the published configuration.
- `2*pi`: no extra factor anywhere in the request, builder, writer or browser.
- Arrays: internal `(Z,R)` with shape `(NZ,NR)`; GEQDSK PSIRZ serializes
  `((psirz(i,j),i=1,nw),j=1,nh)` with R fastest. The config is rectangular
  `NW=65`, `NH=67`.
- Success: all forward gates pass; if export is requested, all generic GEQDSK
  build/serialization gates also pass. Conditioning above warning but below
  failure remains `success_with_warnings` and is displayed.
- Failure: nonfinite, rank-deficient, above failure threshold, invalid topology,
  request/config hash mismatch or failed GEQDSK validation publishes no new
  success.
- Independent path A: all-preset real Kernel/service execution after canonical
  database serialization plus direct set-membership recomputation.
- Independent path B: project reader, independent fixed-width parser, FreeQDSK
  and a second third-party reader compare the emitted rectangular gfile.

## Design contract

- User journey: select/edit a trusted preset, optionally request experimental
  GEQDSK after reading the scale/limitations, solve, inspect truth and
  diagnostics, then download prominent PF currents/gfile or any full artifact.
- Design system: retain accepted semantic tokens, panels, badges, truth banner,
  field groups and artifact buttons. Experimental output uses warning semantics.
- States: ready/off, ready/on, invalid, queued, running, cancelling, forward
  success, warning success, export failure, stale prior result, verified
  download and integrity failure.
- Viewports: desktop `1440x1000`, tablet `820x1180`, mobile `390x844`, reflow
  `640x512`, and 200% zoom.
- WCAG: 2.2 AA; checkbox has a persistent label/description, all downloads are
  keyboard controls, status is semantic, focus is visible, and qualification is
  not color-only.
- Visual validation: deterministic Playwright snapshots plus manual inspection
  of independent U/L groups, long scientific values, warnings and narrow-screen
  artifact actions.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source |
|---|---|---|---|
| `openfusionlab-delivery` | used | Critical cross-boundary change needs all five evidence gates | repository skill |
| Figma design skills | skipped | Accepted design system is preserved; no new screen/library | installed plugin |
| FreeQDSK and `eqdsk` | used | independent gfile parsing without runtime coupling | existing project validation environment |
| Playwright and axe-core | used | canonicalized asymmetric E2E, downloads and accessibility | pinned web development dependencies |
| `imagegen` | skipped | no raster asset is required | installed system skill |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Treating object order as topology | valid asymmetric results falsely fail | unique exact-set comparison and canonical/reversed-order mutations |
| Experimental file appears production-qualified | unsafe downstream use | immutable false truth flag, path/metadata/UI warning, tests rejecting production claim |
| Hidden SI assumptions | physically misleading file | publish complete config/hash and require explicit opt-in |
| Export failure leaves partial/stale files | wrong artifact download | temporary bundle plus fail-atomic Kernel/service publication |
| Extra q/GEQDSK work surprises user | poor responsiveness | default off, measured added-time text and locked running state |
| Browser trusts filename only | tampered or mismatched file | descriptor identity, manifest and byte SHA-256 verification |

## Done when

- [ ] The reported asymmetric error cannot be reproduced after service
  canonicalization.
- [ ] Real Kernel/service tests solve all four presets and preserve exact group
  membership.
- [ ] Mutation tests cover sorted/reversed/missing/extra groups and experimental
  artifact presence/absence.
- [ ] Coil-current download is prominent and every full artifact remains
  integrity-verified.
- [ ] Opt-in produces the three experimental GEQDSK artifacts with
  `production_ready=false`, explicit physical config, rectangular PSIRZ and
  unchanged conventions.
- [ ] Web unit, Chromium E2E, axe, responsive and production build checks pass.
- [ ] Complete relevant Python tests, original checksums and canonical gfile hash
  pass.
- [ ] Detached adversarial review has zero open Critical/Major findings.

## Decisions needed

None. This task does not select a new physical convention. The tracked SI scale
is explicitly a demonstration configuration and the user must opt in; production
qualification remains outside this milestone.
