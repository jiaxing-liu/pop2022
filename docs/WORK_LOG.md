# Work log

This is the durable execution log for handoff. Times use Asia/Shanghai unless a
command records otherwise.

## 2026-07-14 - initialization and PDF review

- The requested parent directory, `/home/cloud/software/openfusionlab/equilibrium`,
  contains an empty read-only `.git/` directory and is not a Git repository.
- The actual repository is `pop2022/`; its initial `main` commit is `9753a33` and
  all original case material was present but untracked.
- Created branch `codex/solovev-stage-1-2-2.5` without modifying original files.
- Environment checks: Python 3.14.4, `gfortran`, `pdftotext`, `pdftoppm`, and
  `pdfinfo` are available. Mathematica and MATLAB were not required or installed.
- Applied the repository PDF-review workflow: rendered every page of
  `JXLIU_POP_2022.pdf` (8 pages, including the publisher cover) at 144 dpi and
  `../g_eqdsk_format.pdf` (2 pages) at 200 dpi under `/tmp/pdfs/`; visually
  inspected all pages and extracted layout-preserving text for search only.
- Initial source census: 3618 files, approximately 779 MiB, and 808 unique SHA-256
  contents. There are 339 duplicate hash groups containing 3149 paths. Key code
  counts are 15 notebooks / 4 unique, 60 `.m` files / 7 unique, and 227 `.f90`
  files / 62 unique. Grid variants dominate the duplicate and parameter-only
  variants.
- Early paper facts captured for later cross-checking, not yet frozen:
  Eq. (1) uses `Delta* psi = -R J_phi`; Eqs. (4) and (11) imply
  `-dp/dpsi = a` and `-F dF/dpsi = b`; Eq. (10) uses
  `psi_match = (1-eta) psi_X`; the paper defines the Green function with elliptic
  modulus `k` while SciPy uses parameter `m=k^2`; the paper states that normalized
  poloidal flux uses `R0^2 B0`; GEQDSK specifies Wb/rad. These items remain subject
  to code/output verification.

## 2026-07-14 - path-complete artifact audit and first code cross-check

- Generated `reference/source_manifest.csv`,
  `reference/original_checksums.sha256`, and the path-complete
  `docs/SOURCE_INVENTORY.md`. The inventory is regenerated only from the ten
  immutable case roots plus the supplied paper and GEQDSK PDF, so project output
  cannot enter the frozen manifest accidentally.
- Stream-profiled all 808 unique contents. The durable
  `reference/source_artifact_profiles.csv` records text/binary classification,
  line counts, numeric row/column shapes, finite ranges, and first/last records.
  The audit found 303 pure numeric-text artifacts, 284 mixed/code text artifacts,
  221 binary artifacts, no stored numeric NaN/Inf, and one intentional empty
  placeholder (`up-down-symm-xu-equation/src/psito.txt`).
- Rendered and visually inspected the first page of all 88 unique PDFs. The only
  multipage PDFs are the already page-complete reviewed paper (8 pages) and
  GEQDSK note (2 pages). Also rendered and inspected all eight unique EPS figures
  and seven valid unique PNG rasters. Two additional `.png` paths are actually
  complete gnuplot `epslatex` wrapper text and have matching EPS evidence.
- Read all four unique Mathematica notebooks, all seven unique MATLAB files, and
  all 62 unique Fortran files. All 18 unique `constants.f90`/`mycoil.f90` pairs
  pass `gfortran -std=legacy -fsyntax-only`; legacy linking is not portable
  because Makefiles contain author-specific absolute paths and some QR variants
  require absent `r8lib.o`/`qr_solve.o` objects.
- Reconstructed the stored legacy matching systems for the four primary cases.
  `B.dat` stores plasma flux rather than the RHS. After reconstructing
  `(1-eta) psi_X-psi_p`, the saved currents satisfy the matrices with maximum
  absolute residuals from `3e-15` to `4e-14`. The 2-norm condition numbers are
  approximately `1.72e9` (symmetric 0.06), `4.48e8` (symmetric 0.08), `2.68e10`
  (asymmetric), and `4.10e9` (triangularity), which motivates SVD diagnostics in
  the Python solver.
- Confirmed from paper, notebooks, MATLAB, Fortran, and stored outputs that the
  source convention is `j_phi=-a R-b/R`, hence `dp/dpsi=-a` and
  `F dF/dpsi=-b`. Recorded all conflicts and inactive stale expressions in
  `docs/DISCREPANCIES.md` rather than modifying originals.

## 2026-07-14 - Stage 1 specification freeze

- Completed the path-specific Mathematica, MATLAB contour, Fortran matching, and
  Fortran-to-Python analyses. The Mathematica document freezes all nine paper
  bases and their first/second derivatives; the MATLAB document records actual
  hard-coded segment indices and replaces them with physical candidate rules;
  the Fortran document records the exact Green/integration/matching workflow and
  its failure paths.
- Built a paper/Mathematica/MATLAB/Fortran/Python variable map that disambiguates
  physical `reference_major_radius_m` from normalized axis `R=1`, analytic
  particular flux from plasma Green flux, and elliptic parameter `m=k^2` from
  modulus `k`.
- Froze the right-handed Wb/rad physics model, source-profile signs, fixed-boundary
  scope, gauge-invariant matching level, explicit coil grouping, and all current
  exclusions. The remaining reply-era `2*pi` discrepancy is isolated for the SI
  derivation and cannot silently enter GEQDSK.
- Defined array order `(NZ,NR)`, dual coefficient implementations, SVD rank/
  condition policy, physical contour selection, ray-root validation, arc-length
  resampling, tensor trapezoid integration, component flux preservation, and
  explicit success/failure states.
- Defined normalized case input, physical GEQDSK configuration, JSON/CSV/NPZ
  outputs, and a validation matrix covering analytic equations, geometry, Green
  functions, integration, matching, paper regressions, convergence, units,
  `2*pi`, CURRENT, Q, non-square PSIRZ order, round-trip, and independent parsing.
- Stage 1 is complete. No decision requiring the project owner has survived the
  available source/data cross-check at this checkpoint; unresolved production
  compatibility questions are recorded as validation work rather than guessed.

## 2026-07-14 - Stage 2 forward solver and paper cases

- Added independent NumPy/SymPy coefficient solvers, physical contour screening,
  ray-root LCFS/matching geometry, explicit filament/current groups, a SciPy
  (m=k^2) ring Green kernel, plasma quadrature, diagnosed PF least squares, and
  component-preserving total flux on `(NZ,NR)` arrays.
- Identified the archived Green-response bias: unsuffixed constants inside the
  original REAL*8 Carlson functions were evaluated in default REAL. Preserving
  that behavior in a test-only translation reproduces all archived matrices;
  production keeps the higher-accuracy SciPy values.
- Added a versioned normalized input model and an atomic generated-output CLI.
  The canonical baseline emits JSON, diagnostics, coefficients/currents and
  geometry CSVs, non-square flux CSV/NPZ, and a two-panel PNG.
- Reproduced symmetric baseline, symmetric high elongation, asymmetric, and
  nonunit-triangularity cases with full-rank PF systems. Detailed values and
  distinctions from the old square matching systems are frozen in
  `docs/REPRODUCTION_STATUS.md`.
- The four-case regression passes in 15.71 seconds with reduced presentation
  grids; the scientific integration, matching, and holdout surfaces remain at
  their canonical resolutions.

## 2026-07-14 - Stage 2 convergence freeze

- Added a cached but independently re-solved convergence runner. Every variant
  rebuilds its source quadrature/matching RHS as required, solves fresh PF
  currents, and validates on dense matching and LCFS curves; no previous current
  vector can leak into a failed row.
- Generated the 50/100/200 source-grid, 1e-2 through 1e-6 eta,
  14/28/50/100/200 matching-row, 128/256/512/720 resampling, and zero through
  1e-8 Green-epsilon-squared scans in 42.28 seconds.
- Added explicit series convergence gates in addition to per-row success. The
  largest accepted sensitivities are 3.195% in PF-current L2 norm for 100 versus
  200 source grids and 0.758% for 100 versus 200 matching rows. Plasma-current
  change for 100 versus 200 is 1.07e-4 relative.
- Frozen the complete result, including solver/Git provenance, at
  `reference/expected_outputs/symmetric_baseline_convergence.json`; interpretation
  and limitations are in `docs/CONVERGENCE_REPORT.md`.
- Stage 2 is complete. The active milestone is now Stage 2.5 normalization,
  profiles, CURRENT, QPSI, and GEQDSK I/O/validation.

## 2026-07-14 - Stage 2.5 SI normalization freeze

- Derived every paper scale from `psi=R A_phi=Phi_p/(2*pi)` and centralized
  reversible conversions in `solver/reference/units.py`; no GEQDSK writer is
  permitted to carry a separate conversion factor.
- Confirmed `psi_SI=R_ref^2 B_ref psi_hat`,
  `J_SI=B_ref J_hat/(mu0 R_ref)`, and both plasma/filament currents use
  `B_ref R_ref/mu0`. Derived `PPRIME=-a B_ref/(mu0 R_ref^2)` and
  `FFPRIM=-b B_ref` from the source signs rather than from the unsigned task
  example.
- Resolved discrepancy D-008: Wb/rad flux already equals total poloidal flux
  divided by `2*pi`; GEQDSK flux fields receive it directly. Total Wb conversion
  is a separate explicitly named operation.
- Added non-unit-scale inverse, current-integral, Grad-Shafranov source, magnetic
  field, and exact-one-`2*pi` tests. Profile integration constants remain explicit
  physical configuration inputs.
- Added the GEQDSK profile layer with mandatory axis/boundary/explicit reference
  surfaces, signed F branch validation, axis-to-boundary arrays for either flux
  ordering, and independent reconstruction/finite-difference diagnostics.
- `PRES/PPRIME` and `FPOL/FFPRIM` use the frozen minus signs. Negative `F^2` is
  fatal; pressure is never clipped and can be retained only under the explicit
  `warn_experimental` policy, which clears production-ready status.
- Stage 2.5 unit/profile checkpoint: `23 passed` in the focused GEQDSK suite.
- Added a strict GEQDSK data model, `6a8,3i4`/`5e16.9` writer, flexible E/D
  reader, repeated-scalar checks, and paired boundary/limiter handling. The
  writer emits no private records and permits `LIMITR=0` without inventing a
  rectangle.
- Froze internal `PSIRZ` order as `(NH,NW)=(Z,R)` and file order as R-fastest.
  A non-square manufactured `1000*j+i` field passes production round-trip and a
  separate fixed-width parser.
- Recorded the supplied format note's `character*10` versus `6a8` conflict and
  `PSIZR` prose typo as D-018/D-019. The executable format/read loop resolves both.
- Stage 2.5 format checkpoint: all `32` GEQDSK unit/profile/format/reader tests
  pass. External third-party compatibility remains distinct from self round-trip.
- Added computed GEQDSK `CURRENT`: the primary value is both the normalized
  LCFS `J_phi` quadrature converted by `B_ref R_ref/mu0` and the same quadrature
  recomputed directly in SI. A declared current sign is an assertion only and
  cannot alter the result.
- Added an independent Ampere-loop check from analytic LCFS gradients. Segment
  integration uses Gauss-Legendre quadrature and explicitly accounts for the
  counter-clockwise `(R,Z)` curve having Stokes normal `-e_phi`.
- On the canonical symmetric baseline, the source and Ampere currents are
  `-1.393060238262845e-3` and `-1.3928294597851752e-3` normalized, a relative
  difference of `1.65663e-4`, below the explicit `5e-3` current gate.
- Derived signed Q as `d(Phi_t)/d(Phi_p)` with `Phi_p=2*pi*psi`, yielding an
  explicit `sign(psi_boundary-psi_axis)` factor for decreasing-flux cases. The
  SI scales cancel; a circular manufactured solution and Hessian axis limit
  independently protect the sign and single `2*pi` factor.
- Implemented ray-root/arclength Q on all strictly interior profile levels,
  field-line-increment validation on every level, and marching-contour validation
  at configured levels. Exact X-point integration is forbidden; the boundary
  uses an explicit hold or linear extrapolation and carries a warning.
- Symmetric-case 192-to-384 ray refinement changes QPSI by `6.74914e-4`
  maximum relative, versus `2.64241e-3` for 96-to-192. At 384 rays/768 contour
  points, refining the marching grid from `101x103` to `301x303` reduces the
  independent q difference from `4.92870e-4` to `1.95098e-5`.
- Added strict physical-export configuration parsing. `R_ref`, `B_ref`, signed
  `BCENTR`, current sign assertion, both flux/`2*pi` convention strings,
  pressure/F references, physical non-square grid, limiter mode, every Q method
  setting, and validation thresholds are mandatory; no physical fallback exists.
- Checked in an explicitly labelled experimental symmetric configuration using
  `R_ref=1.7 m`, `B_ref=3.2 T`, `RCENTR=1.7 m`, `BCENTR=3.2 T`, boundary
  pressure zero, boundary `F=5.44 m T`, `NW=65`, `NH=67`, and `LIMITR=0`.
- Added the physical GEQDSK constructor. It recomputes plasma/coil/total flux on
  the configured rectangular grid, converts only the total to `PSIRZ`, constructs
  profiles/Q/CURRENT, exports the canonical LCFS, and independently checks axis,
  boundary, interior, decomposition, profile, F-vacuum, current, and Q errors.
- Added post-read physical validation for boundary flux/orientation/containment,
  profile derivatives, Q continuity/sign, and limiter count. Added a fully
  separate fixed-width parser that does not call the production reader or its
  tokenization and checks the R-fastest PSIRZ sequence.
- A reduced `NW=17`, `NH=19` end-to-end symmetric integration test passes in
  `14.85 s`; it produces nonzero QPSI, computed negative CURRENT, `LIMITR=0`,
  and passes both physical data validation and independent text parsing.
- Added atomic GEQDSK output with a classic extension-free g-file, JSON metadata
  sidecar, and NPZ physical component fields. Installation is refused unless the
  production reader round-trip, post-read physics checks, and separately written
  fixed-width parser all pass; overwrite is allowed only with this exporter's
  marker metadata.
- Added `export`, `validate`, and `inspect` commands. Export verifies the saved
  Stage-2 input hash, reruns the forward calculation, compares coefficients and
  ill-conditioned PF currents with `result.json`, then builds the physical file.
  Reduced end-to-end CLI validation/inspection passes on `NW=17`, `NH=19`.
- The first full `NW=65`, `NH=67` install attempt was correctly blocked by
  post-read profile validation: `e16.9` FPOL quantization amplified through a
  small flux interval to `1.11656e-4` relative FFPRIM error. Added a conservative
  bound derived from significant digits and the edge derivative stencil; a
  deliberately inconsistent profile still fails.
- Generated and validated the full canonical g-file in `39.70 s`. Its hash is
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`;
  CURRENT is `-6030.577904881337 A`, direct boundary error/span is `3.06012e-3`,
  and Q runs from `10.1293290` to the held interior value `19.8174698`.
- Production reader, independent fixed-width parser, physical post-read checks,
  non-square R-fastest ordering, and all-field round-trip pass. The artifact is
  intentionally `experimental_unvalidated` because no third-party parser or
  externally known sample is available in the supplied repository.
- Final verification completed: all `198` tests passed in `52.44 s` with no
  skips/failures (115 unit, 19 regression, 6 convergence, 58 GEQDSK). The frozen
  original-source SHA-256 check also completed with exit status zero.
- Stage 1, Stage 2, and Stage 2.5 are complete. Work stops here pending independent
  read-only review; no web, WebAssembly, inverse-LCFS, or free-boundary code was
  started.

## 2026-07-15 - external GEQDSK and COCOS review

- Confirmed the frozen source branch at
  `6a9859698c6c5a0113638c946823cce4e8c9227d`, the unchanged canonical g-file
  SHA-256 `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`,
  all original checksums, and the initial `198 passed in 52.49 s` suite. The
  owner authorised the pre-existing untracked POP paper/case trees as immutable
  baseline inputs.
- Created `codex/geqdsk-external-validation` from the frozen commit and added the
  local annotated tag `stage-2.5-review-candidate` to that commit. No remote push
  was attempted or required.
- Installed validation-only PyPI packages FreeQDSK 0.5.2 and eqdsk 0.8.0 in the
  project virtual environment; fortranformat 2.0.3 was their shared transitive
  dependency. Core solver dependencies and the system Python were not changed.
- FreeQDSK and eqdsk both read every canonical scalar, profile, boundary, empty
  limiter, and PSIRZ value with zero numerical difference from the project
  reader. Their native PSIRZ APIs use `(R,Z)=(65,67)` while the project uses
  `(Z,R)=(67,65)`; twelve point checks and explicit one-boundary transpose
  adapters prove the file sequence is R-fastest.
- Added a manufactured non-square `psi_test(R,Z)=R+10 Z` order test with ten
  asymmetric samples. Added FreeQDSK 0.5.2's official randomised `(69,175)` test
  fixture, its MIT license/provenance, and bidirectional project/third-party
  round-trips.
- Both third-party writers preserve all semantic fields, `LIMITR=0`, continuous
  non-duplicated boundary points, signs, and COCOS when conversion is disabled.
  Literal Fortran `E16.9` output retains nine significant digits; the maximum
  relative reserialization change is `4.93e-9`, within the analytically derived
  half-output-unit bound. The project writer/reader and canonical g-file were not
  modified.
- The frozen coordinate direction, Wb/rad unit, negative CURRENT, positive
  BCENTR/FPOL/QPSI, and increasing axis-to-boundary flux uniquely identify COCOS
  3 with eqdsk. The package's default target COCOS 11 is explicitly disabled and
  covered by a conversion regression. No sign or `2*pi` discrepancy remains.
- Generated the durable machine report at
  `reference/expected_outputs/external_geqdsk_validation.json` and documented
  the field table, PSIRZ samples, fixture, round-trips, COCOS derivation, and
  package APIs. External compatibility passes; overall status is conservatively
  `PASS_WITH_LIMITATIONS` because exact-separatrix QPSI remains the documented
  last-interior hold rather than a direct X-point integral.
- Final verification passed: the external marker selected and ran all 13 new
  tests (`13 passed, 198 deselected in 1.32 s`), and the complete installed
  suite reported `211 passed in 54.21 s` with no skips/failures. Original-source
  checksums and the canonical g-file hash remain unchanged.
- This review remains strictly limited to baseline freeze, external GEQDSK, and
  COCOS validation. No inverse LCFS, free-boundary, web, TypeScript, or
  WebAssembly work was started.

## 2026-07-15 - delivery workflow and future roadmap

- Fast-forwarded `codex/geqdsk-external-validation` into `main` at `9737a05` and
  created the local annotated tag `stage-2.5-external-validation-pass`; the
  immutable untracked POP sources were preserved.
- Created `codex/delivery-workflow-roadmap` and a dependency-ordered M1-M8
  roadmap. It distinguishes a frozen-plasma field diagnostic, constrained
  re-equilibration, and a self-consistent free-boundary equilibrium before any
  post-PF-current LCFS implementation.
- Consulted official Codex guidance, GitHub Spec Kit, Google Engineering
  Practices, Playwright, W3C WCAG 2.2, Storybook, and Figma design-system
  guidance. Added the repository skill `$openfusionlab-delivery`, deterministic
  manifest gates, five evidence templates, and physics/software/UI attack packs.
- Planned the installed Figma library/design skills for the later design
  milestone. The example Opendesign name is explicitly unverified and was not
  installed or claimed.
- A read-only second pass found three major false-success paths: fake/mismatched
  Git refs, a successful status exit for partial work, and undisclosed accepted
  limitations. Commit `54d1907` fixed all three with real Git ancestry/equality,
  acceptance-only status success, and exact accepted-finding disclosure.
- Workflow regressions increased from 9 to 13 and pass. The full repository now
  reports `224 passed in 53.47s`; official skill validation, original-source
  checksums, `git diff --check`, and protected-path checks pass.
- Canonical g-file SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
  No solver, expected result, input case, physics convention, inverse solver, or
  browser code was changed.
- M1 is `PASS_WITH_LIMITATIONS` only because this medium-risk bootstrap used a
  role-separated review in the same context. High/critical tasks are now blocked
  unless reviewed from a fresh or detached context. Work stops after merge; M2
  scientific qualification remains planned and unstarted.
- Fast-forwarded the accepted workflow branch into `main` at `2a62aa0` and added
  the local annotated tag `workflow-bootstrap-pass`. No remote push was required.

## 2026-07-15 - complete task 1–45 execution plan

- Created `codex/program-execution-plan` from `main` at `d239cb0` and mapped all
  45 owner tasks exactly once to a frozen, qualified, active, or planned state.
- Expanded the remaining work into M2–M15 with automatic successor activation,
  ending only after independently qualified production deployment and rollback
  evidence.
- Added Cloudflare read-before-write and rollback policy plus root ignore rules
  and regressions for `.env`, `.dev.vars`, and `.wrangler/`; no secret was read.
- Adversarial review found two major plan defects. Commit `b9643a4` separated
  frozen-source preview from exact re-equilibrated response and protected future
  Wrangler secret/state paths. Both findings pass re-review.
- Acceptance-tested ref `d904721` passes 228 tests in 55.38 s, all frozen-source
  checksums, `git diff --check`, and the unchanged canonical g-file hash
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Decision is `PASS_WITH_LIMITATIONS` only for same-context review of this
  medium-risk plan. M2 is active and requires detached/fresh scientific review.

## 2026-07-15 - M3 PF-current response physics specification

- Created `codex/pf-response-spec-m3` from the scientifically qualified M2
  acceptance ref and completed `OFL-PHY-002` without editing the forward solver.
- Selected two non-overlapping models: `frozen_source_preview` is always a
  non-equilibrium/non-exportable diagnostic; the exact model is a structured-grid
  free-space Grad–Shafranov solve preserving signed continuum `I_p` and
  magnetic-axis pressure.
- Selected a sparse elliptic solve with independently checked Green outer
  boundary, damped Picard plus separately tested fallback, adaptive continuation,
  branch topology tracking, and atomic failure results. A finite analytic basis
  is not accepted as the exact model.
- Detached review of implementation `8782474e6fa9e5231371a319333348bda6bc2e6b`
  found six Major and one Minor issue: discrete/continuum current conflict, false
  preview/exact response order, unproven exact anchor, absent range policy,
  incomplete exact-GEQDSK gate, ambiguous residuals, and implicit PF scale/span.
- Fix `2c459b2b1657469956bcade93edf40fc379105b9` resolves all findings. It requires
  two independent continuum-current paths, a bridge-qualified exact anchor,
  separate Taylor/model-form errors, empty public exact domain before M6,
  `supported_current_domain.json`, physical residual formulas, and full
  CURRENT/profile/Q/COCOS/PSIRZ/two-reader export requalification.
- Detached focused re-review passed all seven finding assertions and 13 M3
  regressions. The complete repository reports `267 passed in 56.85 s`; original
  checksums and canonical g-file hash remain unchanged.
- No M4 response solver, M5 free-boundary implementation, browser, design,
  TypeScript/WASM, or deployment work was included in M3.

## 2026-07-15 - M4 frozen-source PF-current response

- Created `codex/frozen-source-preview-m4` from the accepted M3 ref and completed
  `OFL-RSP-003` without changing the frozen forward solver or physical
  conventions.
- Added a content-addressed, read-only `forward_matched_anchor`, exact signed PF
  group vacuum-field superposition on non-square `(NZ,NR)` grids, direct-Green
  held-out checks, whole-grid stationary-point scans, Hessian classification,
  tracked axis/X branches, and an axis-connected ray-root separatrix proxy.
- Added implicit axis/X/crossing/extremum/shape derivatives and an adaptive
  `h`/`h/2` complete nonlinear frozen-source oracle. Exact-X top/bottom extrema
  reuse the nonsingular tracked saddle derivative. Area and perimeter use only
  convergence-gated finite differences.
- Added combined ellipsoidal, actual coil-flux, and predicted critical-motion
  trust gates; outside-trust linear predictions are suppressed. Named input,
  topology, branch, domain, and conditioning failures never carry stale arrays.
- Added atomic JSON/CSV/NPZ/PNG output and CLI. Every document repeats COCOS 3,
  `psi=Phi_p/(2*pi)`, Bp/current/length/flux normalization, no extra `2*pi`, and
  immutable `is_equilibrium=false`/`geqdsk_export_allowed=false` flags. The
  GEQDSK CLI explicitly rejects this model.
- Detached review of implementation `665b49e8` found five Major and three Minor
  issues: combined-vector trust, zeroed FD-only rows, incomplete anchor hash,
  ungated FD-only convergence, competing limiting saddle, omitted convention
  metadata, failed-Jacobian output, and invalid-input failure robustness.
- Fix `11e645b0` resolves all findings with dedicated regressions. Detached
  focused re-review at the exact fix ref passed all eight assertions and
  `22 passed in 38.51s`.
- Complete verification reports `289 passed in 97.06s`; original-source
  checksums pass and the canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- No exact/free-boundary solve, supported physical current range, changed-current
  GEQDSK, browser, design, portable core, or deployment was started. M5 is next.

## 2026-07-15 - M5 exact free-boundary implementation (pre-review)

- Created `codex/free-boundary-continuation-m5` from accepted M4 ref `d2a486b`
  and specified critical-risk task `OFL-FB-004` before product edits.
- Added a non-square sparse `Delta*` solver with manufactured convergence,
  two independent continuum-current paths, boundary-only Green caching, vertex-
  split cut-cell moments, moving-support topology, fixed-`Ip`/fixed-`p_axis`
  closure, and topology-gated Type-II Anderson iteration.
- The exact anchor converges in 13 maps with nonlinear/PDE/independent-boundary
  residuals `5.82e-9`/`9.52e-9`/`1.18e-9` and passes every frozen forward bridge
  gate. Its state ID is `c8acce8e...ae57`.
- Added secant-predicted continuation with 1/8 maximum steps, rollback/halving,
  exact zero identity, named failures and no stale arrays. Positive, negative,
  combined, refined and return paths all reached `s=1`; path-refinement and
  return field differences are `9.77e-9` and `7.64e-9` of anchor span.
- Added atomic truth-labelled JSON/CSV/NPZ/PNG output and CLI. Every M5 state is
  still `experimental_unqualified`, `exact_geqdsk_qualified=false`, and
  `geqdsk_export_allowed=false`; no public current domain is claimed.
- Non-slow M5 tests report `19 passed, 1 deselected`; the full path matrix is
  frozen in `reference/expected_outputs/free_boundary_m5_qualification.json`.
- Detached adversarial review, repairs, full repository verification and M5
  acceptance remain pending. M6, external solver comparison, exact changed-
  current GEQDSK, portable/browser/design/deployment work have not started.

## 2026-07-15 - M5 adversarial repair and acceptance

- Detached review of `84899bce` found one Critical, seven Major and one Minor
  defect: actual nodal current was not gated, the physical Green oracle shared a
  kernel, refinement regrew, content/bridge/completion could be forged, success
  evidence/failure JSON was incomplete, profiles were implicit, anisotropic box
  margin was wrong, and failure/symmetry mutations were incomplete.
- Product repair `98899044` adds conservative nodal source projection,
  independent Carlson and boundary-moment oracles, complete state addressing,
  strict bridge/lineage/completion contracts, explicit profiles, per-run path
  caps, per-axis margins and executable mutation coverage.
- The hardened anchor converges in 15 maps. Nonlinear/PDE/independent-Green
  residuals are `6.85547e-9`/`9.31397e-10`/`1.53273e-9`; actual nodal current is
  `-0.001392839233483345` and the independent current error is `5.10459e-9`.
- All five qualification paths pass in `750.707 s`; refined and return paths
  each use 16 attempts capped at `0.0625`. Coarse/refined and return field errors
  are `6.35511e-9` and `8.82860e-9` of anchor span.
- Focused detached re-review at `a98141d` reports `35 passed, 1 deselected in
  47.83 s`, blocks every original attack and leaves the review tree clean.
- Complete M5 verification reports `36 passed in 165.76 s`; the complete
  repository reports `325 passed in 262.08 s`. Source checksums pass and the
  canonical Stage-2.5 gfile hash remains `878f3331...76c78b5`.
- Accepted M5 content is `d27e92a`. M5 remains exact-GEQDSK-forbidden and has no
  public current range until M6; browser/design/deployment work has not started.

## 2026-07-16 - single Python Kernel and local-container architecture

- Created `codex/single-python-kernel-architecture` from accepted M7 ref
  `f99c744` and completed high-risk task `OFL-ARCH-001` without changing solver
  code, physics, reference outputs or Cloudflare external state.
- Accepted ADR-002: exactly one transport-independent Python scientific Kernel;
  Pages/Tunnel thin client; same-image API and one exact-worker supervisor;
  same-host SQLite WAL metadata and content-addressed local artifacts.
- Froze the measured operating split: prepared preview is synchronous; exact
  continuation and exact GEQDSK are queued.  One exact job runs at a time with a
  hard child-process deadline, numeric admission bounds and idempotent submit.
- Froze no-public-port Tunnel networking, exact cross-origin session/CORS/CSRF
  rules, least-privilege per-service containers, online SQLite/artifact backup,
  fresh-root restore, secret reprovision and host migration.
- Rewrote requested tasks 34–45 so the first release contains no second
  TypeScript/WASM/Pyodide scientific implementation.  Generated browser types
  will be transport-only; scientific artifacts remain server-generated.
- Detached review of `6ff1972` found six Major gaps in deadline enforcement,
  networks, idempotency/capacity, session security, container privilege and
  secret mutation coverage.  Fix `497b841` resolves all six and detached replay
  passes every original attack.
- Architecture/workflow tests report 16 passed in 0.78 s.  The complete
  repository reports 359 passed, 1 documented FreeGS environment skip in
  580.14 s.  Source checksums pass and the canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- No Kernel facade, API, Compose stack, database, UI, DNS, Tunnel or deployment
  resource was implemented in this architecture milestone.  M8 Kernel facade
  and versioned product contracts is next.

## 2026-07-16 - M8 transport-neutral Python Kernel contract

- Created `codex/kernel-facade-contracts-m8` from accepted architecture ref
  `d303665` and completed high-risk task `OFL-KERNEL-001` without editing any
  accepted scientific module or frozen physical convention.
- Added one lazy `solver.kernel` facade for capabilities, forward, exact-state
  preview, qualified exact equilibrium and evidence-bound exact GEQDSK.  Strict
  requests contain no host/evidence/output path; responses repeat COCOS 3,
  signs, normalization, `2*pi`, `(Z,R)` ordering, truth and provenance.
- Added recursively immutable Python contract values, canonical request hashes,
  atomic non-overwriting artifact manifests, explicit version migration policy,
  strict CLI and lazy trusted-resource preparation.
- Generated closed request schemas, a six-branch operation/success response
  schema, manifest schema and discriminated transport-only TypeScript types.
  Live non-square scientific goldens cover all success operations and named
  version/certificate/domain failures.
- Detached review of `50b34e8` found six Major and two Minor defects in deep
  immutability, type parity, response strictness, forward qualification, CLI,
  identity cost, artifact symlink parents and manifest correlation.  Fix-time
  testing found one additional Major in masked Jacobian NaN serialization.
- Fix `41a7eb5` resolves F001–F009.  Unsupported analytic Jacobian cells are
  explicitly `null` only where `analytic_mask=false`; no other non-finite value
  is accepted.  Generic forward remains an equilibrium but is reference-only
  and never production GEQDSK-authorized.
- Detached fix replay blocks all original attacks. Kernel tests report
  `33 passed in 86.85 s`; contract and real golden generators are byte exact.
  The complete repository reports `392 passed, 1 skipped in 622.39 s`.
- Original-source checksums pass and the canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
  No API, SQLite schema, container, website, browser solver, DNS or deployment
  resource was implemented. M9 local service is next.

## 2026-07-16 - M9 local service boundary

- Created `codex/local-service-m9` from accepted M8 ref `707e55d` and specified
  `OFL-SVC-002` before implementation. No scientific module, reference output or
  physical convention changed.
- Added exact-origin/CSRF/Argon2 session security, a strict FastAPI adapter,
  SQLite WAL schema v2, idempotent bounded jobs, one offline worker, disposable
  parent-death/deadline-supervised children, immutable verified artifacts,
  online backup/fresh restore and hardened Compose roles.
- The initial detached review found eight Major and two Minor issues in secret
  path handling, actual mount capacity, spawn orphans, event mutability, backup
  parents, worker identity, restored authority, explicit owner credential
  policy, API egress and diagnostics. Fix replay found three more Major races/
  paths and the container drill found one Minor Compose configuration gap.
- Final product ref `521de47` resolves F001–F014 with deterministic regressions.
  A clean detached tree reports `45 passed in 7.65 s`.
- Hardened image `sha256:884db8...37774` ran API/worker as UID 10001 with
  read-only roots, no capabilities, worker network none and an internal origin
  bridge. The repaired disk check first rejected the actual roughly 8 GiB bind
  under the 20 GiB default, then passed all readiness components with a recorded
  1 GiB temporary override.
- A real exact job succeeded once with frozen manifest `5a11b530...2291a`.
  Integrity passed; a seven-file online backup verified; fresh restore retained
  schema/job/manifest while revoking every session and offlining every worker.
  Temporary containers/networks were removed and `.env`/Cloudflare state were
  never read.
- Final focused Kernel/workflow tests report `49 passed in 88.02 s`; the complete
  repository reports `437 passed, 1 documented FreeGS environment skip in
  615.01 s`. Original checksums pass and the canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- M9 acceptance-tested ref is `86f9f3e`; the accepted tag is
  `local-service-v1-accepted`. M10 design system and high-fidelity product states
  are next; no browser scientific Kernel or public deployment was started.

## 2026-07-16 - M10 product design system and responsive compositions

- Created `codex/product-design-m10` from accepted M9 ref `2a5a8df` and froze
  high-risk task `OFL-UI-001` before product implementation.  Figma tools were
  installed but not callable; no trusted exact Opendesign package was available,
  so the recorded auditable alternative is code-native tokens/HTML/CSS/SVG.
- Added product/IA/truth-state/chart contracts, 86 semantic tokens, local
  Fontsource assets, responsive public-home and Explorer compositions, pinned
  Playwright/axe validation, display-only accepted Kernel fixtures and
  deterministic screenshot evidence.  No service or scientific module is
  imported by the prototype.
- Detached review of initial implementation `260ab2f` found four Major and one
  Minor defect: false exact geometry/coil signs, ambiguous prior/current
  diagnostics, unsupported selectable cases, blank initialization failures and
  a non-copyable truncated result ID.
- Repair `06b090b` introduced content-addressed accepted plot samples, one R/Z
  display mapping, actionable/provenanced diagnostics, the sole Kernel-v1 case,
  visible loading/no-script/fetch failure and complete-ID copy.  Re-review then
  found a common-source polarity-test loophole; final ref `2857438` derives
  polarity from signed accepted current and independently verifies the label.
- A deliberate PF1 negative-current/positive-label mutation failed as required.
  The final detached tree reports `20 passed in 32.6 s` and no tracked diff.
  Two complete captures are byte-identical across 18 PNGs plus manifest with
  aggregate digest
  `28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c`.
- The complete repository reports `437 passed, 1 documented FreeGS environment
  skip in 613.64 s`; original checksums pass, one-Python-Kernel architecture
  remains true and canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- M10 acceptance-tested ref is `6a1b54f`; accepted tag is
  `product-design-v1-accepted`.  M11 API-backed thin site/Explorer is active
  next. No production web app, browser solver, Cloudflare resource or deployment
  was started in M10.

## 2026-07-16 - M11 production site and API-backed Explorer

- Created `codex/site-explorer-m11` from accepted M10 ref `24863d5`, froze
  high-risk task `OFL-WEB-001`, and implemented a static React/TypeScript thin
  client without changing the Python scientific Kernel or frozen physics.
- Added public Home/Model/Guide/Formats, Login and protected Explorer routes;
  strict CSP/local assets; one-use challenge/CSRF-in-memory sessions; seven
  signed coupled-domain controls; preview and asynchronous exact-job states;
  response-only non-square R-Z rendering; diagnostics and stale evidence.
- Initial detached review of `418b3e1` reproduced three Major and two Minor
  defects: incomplete capability identity, incomplete request/result binding,
  incomplete visual matrix, preview identity mislabelling and lost structured
  error codes.
- Repair `e620b8d` makes the service recompute the domain certificate, freezes
  the complete capability into browser contract generation, binds preview and
  exact scientific response identities before render, separates request hash/
  correlation/state identities, preserves error codes and adds the full
  four-viewport truth-state matrix plus reduced-motion evidence.
- Fresh detached re-review installed 129 lockfile packages and rejected the
  original attacks. It reports 24 formal web unit tests (26 with temporary
  attacks), 8 focused service attacks, 33 Chromium tests in 53.6 s and 120
  Kernel/service/workflow tests in 95.94 s; the detached tree returned clean.
- Manual image review covered exact desktop, failure tablet, exact/stale/failure
  mobile and preview/stale reflow. A focus-induced mid-page stale screenshot was
  corrected by deterministic top-scroll normalization before acceptance.
- Complete repository verification reports `445 passed, 1 skipped in 622.60 s`.
  Original checksums pass, the one-Python-Kernel architecture remains true and
  canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- M11 acceptance-tested ref is `70088e5`; the intended tag is
  `site-explorer-v1-accepted`. M12 integrity-checked downloads/import/history is
  active next. No browser scientific solver, IndexedDB result store, Cloudflare
  resource or deployment write was added in M11.

## 2026-07-16 - M12 verified local data workflows

- Created `codex/local-data-m12` from accepted M11 ref `69c4406`, froze
  high-risk task `OFL-DATA-001`, and added owner-scoped manifest retrieval,
  bounded hash-verified downloads, deterministic ZIP packaging, strict case
  JSON, bounded IndexedDB history, presentation exports and an explicit
  same-state exact-GEQDSK job.
- Initial detached review of `0a8e96a` found four Major defects: GEQDSK request
  currents were not fully bound, re-hashed nested secret/unknown case fields
  were accepted, ZIP paths allowed control characters, and progress/success
  visual evidence was identical.
- Repair `f17a9f4` binds `baseline + delta`, enforces operation-specific exact
  schemas and normalized secret aliases, rejects C0/DEL paths, resets polling
  per job and freezes distinct inspected progress/success images.
- Fresh detached re-review installed 131 locked packages and passed 67
  formal/attack browser tests, 12 service storage/result attacks, production
  build, one-Kernel architecture and all eight M12 Chromium workflows.
- Complete acceptance reports `455 passed, 1 skipped in 631.19 s` and `41
  passed` Chromium scenarios. All 3,618 original checksums pass, both npm audits
  report zero vulnerabilities and canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- M12 is accepted with no open finding. No Python scientific algorithm, frozen
  convention, Cloudflare resource or public deployment was changed; M13
  browser parity/cross-browser/accessibility/visual/performance qualification
  is active next.

## 2026-07-16 - M13 browser release qualification

- Created `codex/browser-qualification-m13` from `local-data-v1-accepted`,
  froze critical task `OFL-QA-001`, and added live Python browser evidence,
  route splitting, strict rectangular transport validation, three-engine
  journeys, full A/AA state scans, visual baselines and frozen byte/runtime/
  heap budgets without adding browser scientific code.
- Initial detached review of `a39b5db` proved a real false-green manifest attack
  and found incomplete state scans/login, warm-context performance sampling,
  mutable WebKit tag use and incomplete failed-gate reporting.
- Repair `4d130c0` binds the complete response/manifest descriptor set, expands
  every engine's executable state matrix, samples ten cold Home contexts, pins
  the official WebKit image by digest and atomically records PASS or FAIL.
- Fresh detached re-review regenerated eight live Kernel entries, rejected the
  original descriptor-removal attack, passed 65 browser unit tests, 63
  workflow/service tests, 15 Chromium/Firefox and 7 read-only WebKit scenarios.
- Final one-command acceptance passed 12/12 gates: 456 Python tests with one
  inherited FreeGS environment skip, 41 strict Chromium scenarios, all 3,618
  original checksums, one-Kernel architecture and unchanged canonical gfile.
- M13 is accepted with no open finding. No Cloudflare resource, DNS, Tunnel,
  `.env` secret, Python scientific algorithm or physical convention changed;
  M14 deployment is active next.

## 2026-07-16 - M14 local deployment candidate and external permission gate

- Created `codex/cloudflare-deployment-m14` from accepted M13 ref `b5e645e7`,
  froze high-risk task `OFL-DEPLOY-001`, selected Pages Direct Upload and one
  outbound remote-managed Tunnel without adding a browser scientific Kernel.
- Added strict dotenv parsing, redacted/private inventory, hash-bound live-state
  plans and journals, exact Pages/Tunnel/domain/DNS preconditions, pinned
  Wrangler 4.111.0, semantic Pages/API rollback and an independent remote
  asset/header/TLS/CORS verifier. Analytics remains disabled.
- Built application image
  `sha256:27fd25d70a23920ec474735266105720f3310351e4636cc34f16e9950178adc1`
  and pulled cloudflared 2026.7.2 at exact digest
  `sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d`.
  Production API has no host port and worker network is none.
- A real protected local journey completed login/CSRF, preview and
  `exact_geqdsk` in 76.90 s, then downloaded and independently verified all
  eight artifacts. An online 37-file backup verified; fresh restore passed
  integrity and completed a new 78.96-second exact/download journey.
- Initial detached review found eight Major issues in readiness, SameSite
  staging, CORS, mutation journals/inverses, resource ownership, executable
  remote browser evidence, redirect ownership and mounts. The repair review
  found four more Major CSP/API-shape/canonical-identity race paths. Final code
  ref `cb1d10c` resolves F001-F012; a clean detached tree reports 104 full and
  16 focused passes, plus 65 frontend unit and 41 local Chromium passes. The
  production web build
  remains 251,570 B raw / 78,969
  B gzip eager, and its 37-file manifest is
  `77fb6020f65145c05b09f2ab0e654f5e8f91d290c3c549b92ffb05a0a347a9e3`.
- The 10:43:02 UTC read-only Cloudflare recheck proves token/Zone/DNS reads but
  Pages and Tunnel reads remain HTTP 403. Redacted snapshot is
  `3f082d38a653310c43e0f0699b78d418d502f9542d7d345a43dc8ddf41595442`;
  the blocked plan is
  `0cc2340748c4cfae628ba5589bb26c9ec4a100a31f3b07d9e4cdf25574e08e18`
  and names only `pages_read` plus `tunnel_read`. No external write occurred.
- M14 local fix gate passes, original checksums pass and the canonical gfile is
  unchanged. The final complete repository run reports `558 passed, 1`
  documented FreeGS environment skip in 614.76 seconds. M14 is not accepted and
  M15 has not started. Remaining work is a replacement/reissued scoped token,
  live preview/main/apex/API deployment, remote exact/outage checks, rollback
  rehearsal and acceptance.

## 2026-07-17 - M14 live deployment, adversarial repair and rollback acceptance

- Verified the replacement account-owned token through all six required read
  probes and created only the task-scoped Direct Upload Pages project, remotely
  managed `openfusionlab-api` Tunnel, proxied API CNAME and proxied apex CNAME.
  Final inventory has one Pages project, eight DNS records and a healthy Tunnel;
  all original MX/TXT and unrelated records are unchanged.
- Deployed the immutable preview and main bundle. The accepted 37-file manifest
  is `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3`;
  remote validation re-downloaded 34 served assets and checked TLS, SPA,
  security/cache/robots headers and protected-route CORS.
- Repaired five live Major findings: Docker 29's exact `none` network
  projection (F018), apex CNAME-before-activation ordering (F019), safe
  process-scoped DNS qualification (F020), Cloudflare automatic analytics
  injection blocked with `no-transform` (F021), and warning-qualified exact
  browser acceptance (F022). One stale workflow-key assertion became resolved
  Minor F023.
- Final public protocol qualification completed login/CSRF, preview,
  exact-GEQDSK and verified 8/8 artifacts in 83.71 s. Final same-site Chromium
  completed login, exact, manifest/files/ZIP, axe and responsive checks in
  86.48 s. Connector outage and API-DNS outage each passed 2 applicable tests
  with 2 intentional mode skips and exposed no stale success.
- Rehearsed production Pages rollback, two partial domain recovery paths, and the
  complete inverse in required order. DNS counts moved 8 → 7 → 6 → 7 → 8 as
  domain/API were removed and restored. Final no-port, apex-only-CORS container
  evidence passes 24/24 checks.
- Local gates pass: 3,618 original checksums; canonical gfile unchanged; 572
  tracked files contain zero active token/password values; 65 web unit tests;
  41 Chromium E2E tests; 113 deployment/container/provenance tests. The final
  complete Python run reports 567 passed and one documented FreeGS environment
  skip in 624.32 s.
- M14 decision is `PASS_WITH_LIMITATIONS`: rotate/narrow the API token disclosed
  in the conversation and qualify a physically separate backup plus public
  capacity in M15. M15 has not started; no scientific convention or original
  source changed.

## 2026-07-17 - Two-mode product subdomain deployment and recovery review

- Created `codex/equilibrium-subdomain-deployment` from accepted two-mode ref
  `bf07ab4`; added only the exact Pages association and proxied CNAME for
  `equilibrium.openfusionlab.com`. The root remains a compatibility entry and
  API/Tunnel plus all unrelated DNS remain unchanged.
- Upgraded API/worker to service 1.1.0/schema 3 after a verified 88-file online
  backup and networkless fresh-root restore. A reproduced concurrent migration
  race was repaired with a process lock; final database integrity is OK with
  zero active jobs.
- A real target-design job exposed missing `git` in the minimal image; env-first
  build provenance repaired artifact publication. Live current exact/GEQDSK and
  target forward/artifact workflows then passed at the product subdomain.
- Repaired result polarity-text contrast after a real Axe failure, while
  preserving scientific plot colors. Final production Chromium passed four
  applicable tests in 111.07 seconds; outage passed two applicable tests with no
  stale result.
- Rehearsed latest Pages rollback, domain/CNAME inverse and migration-predecessor
  Pages rollback, verified the old root and API, then restored from a fresh
  inventory/plan/journal and requalified all live bytes and workflows.
- Detached review reproduced one Major partial-journal recovery gap. Repair
  `dba0602` makes partial create/activation/delete response loss resumable and
  digest-bound; detached re-review passes all six attacks with no open finding.
- Final local evidence: 606 Python tests passed with one inherited FreeGS skip
  in 639.23 seconds; 75 web unit and 45 local Chromium tests passed; all 3,618
  original checksums and the single-Kernel guard pass; canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## 2026-07-17 - Target identity repair and verified artifact release

- Reproduced the reported `asymmetric_baseline` browser failure while the
  Python Kernel itself succeeded. The browser treated JSON object enumeration
  order as topology identity after database canonicalization. Current groups
  now use exact duplicate-safe set membership; all four presets complete real
  Kernel/service paths.
- Added a prominent integrity-verified `forward/coil_currents.csv` download and
  complete artifact list. The disabled-by-default experimental export uses the
  explicit tracked `R0=1.7 m`, `B0=3.2 T`, COCOS-3 configuration and publishes
  gfile, metadata and component NPZ atomically while retaining
  `production_ready=false`.
- Detached review found and repaired six Major publication/UI defects: stale
  same-revision result binding, missing export destination, parent/request
  provenance binding, Pages fallback-cache propagation, cross-language JSON
  number identity and expanded artifact-list overflow. No finding remains open.
- Deployed service 1.2.0 and Pages v1.1.2. Remote validation matched 34 assets;
  production Chromium passed four applicable target-artifact scenarios in
  195.93 seconds. The downloaded 99,573-byte asymmetric gfile (`NW=65`,
  `NH=67`) matched FreeQDSK 0.5.2 and eqdsk 0.8.0.
- The complete repository reports 621 passes and one inherited FreeGS
  environment skip in 910.44 seconds. Target service has 33 passes; web unit
  has 77 and local Chromium 46 passes.
  All 3,618 original checksums and the one-Kernel guard pass; the canonical
  gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
  M15 has not started.

## 2026-07-17 - Kernel/UI capability parity, bilingual client and explicit scales

- Started critical workflow `OFL-UI-003` from accepted ref `db5e5d5`. Audited
  Kernel, service and browser surfaces into
  `docs/KERNEL_UI_CAPABILITY_MATRIX.md`; safe qualified controls are exposed,
  derived algorithms and diagnostics are read-only, and sensitive/unimplemented
  numerical variants remain absent.
- Target design now exposes bounded matching-point count and validated `eta`
  options. Results explain square versus overdetermined SVD least squares and
  show matrix dimensions, rank, condition, singular values, residuals, dense
  hold-out error, current amplification, coefficient/geometry/stage diagnostics
  and plasma/PF/total flux decomposition.
- Forward experimental GEQDSK accepts two compact physical-scale modes:
  explicit `(R0, B_ref)` or `(R0, signed target Ip)`. The Kernel derives the
  reference field for target-current mode and verifies calculated integrated
  current; `CURRENT` is never overridden. Pressure, normalized non-square grid
  and user limiter are explicit, while COCOS 3, signs, F branch, `2*pi`, Q and
  validation controls remain frozen.
- Added English and Simplified Chinese canonical routes using pinned React Intl
  and FormatJS catalogs. Locale is presentation-only; a browser regression
  compares canonical scientific payloads across locales. Chinese desktop,
  tablet, mobile and 200-percent-reflow states have deterministic visual and
  accessibility evidence.
- The architecture remains one server-side Python scientific Kernel. No
  TypeScript/WebAssembly solver, new equilibrium model, free-boundary expansion,
  original source or accepted physical convention was introduced. Final test,
  detached-review, deployment and acceptance evidence are recorded in
  `workflow/tasks/OFL-UI-003/`.

## 2026-07-17 - OFL-UI-003 repair, rollback rehearsal and acceptance

- Detached review found six Major gaps: stale demonstration-scale wording,
  incomplete Jacobian presentation, undisclosed frozen numerical settings,
  rank-deficient mirrored matching minima, blank SI coil-current exports and no
  additive Kernel-1.1.0 golden corpus. Repair `ec04e0b` resolves all six while
  preserving the accepted Kernel-1.0.0 corpus.
- A clean detached repair replay passed 16 targeted real-Kernel/artifact/golden
  tests in 121.48 seconds. Full local evidence passed 624 Python tests with one
  inherited FreeGS environment skip, 82 web unit tests and 53 Chromium tests;
  all 580 English and 580 Chinese keys matched.
- Built `openfusionlab-equilibrium-service:1.3.0-ui003` at image
  `sha256:b8dec6a6d9b91f4985d6e84a9be1b9aa8a8c6c51df780919598fa81c3fd7c108`.
  A 421-file pre-upgrade backup and non-root networkless fresh-root restore
  passed before API/worker replacement. Production remains no-host-port with
  one networkless worker; final container evidence passed 24/24 checks.
- Deployed web 1.2.0 bundle
  `a40f15fd3a96610e0551cfa1b4295bdd678b25ee5f3e486732237106a290dc99`.
  A first live run exposed only Minor F008 in remote-test URL/locator
  assumptions; `7cbf21f` fixes the test contract without changing product or
  science behavior.
- Rehearsed connector outage and Pages rollback to the predecessor bundle,
  validated both, restored the exact target bundle and waited for custom-domain
  edge convergence. Final remote validation matched all 44 served files plus
  headers/CORS/readiness; service 1.3.0 and Kernel 1.1.0 passed.
- The final production Chromium journey passed four applicable scenarios in
  269.21 seconds: English/Chinese public routes, login/current exact/ZIP,
  independent asymmetric target, no export, Mode A, Mode B, SI PF-current CSV,
  both gfiles, accessibility and reflow. Two mode-exclusive scenarios were
  intentionally skipped.
- All 3,618 original checksums pass; the accepted Kernel-1.0.0 corpus has no
  diff; the canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
  `OFL-UI-003` is accepted with explicit fixed-boundary GEQDSK,
  single-host/capacity and exact-X QPSI limitations. No reverse LCFS, browser
  Kernel, registration or M15 work was added.

## 2026-07-18 - Manual deployment and operator handoff runbook

- Started documentation task `OFL-OPS-004` from accepted `main` ref
  `2876ce70eebf8d6e2c0abe52656dfcc7fb65132c` without changing live Cloudflare,
  Docker, DNS, Tunnel, data, secrets or scientific code.
- Added `docs/MANUAL_DEPLOYMENT_UPDATE.md` as the recurring source for the
  accepted Direct Upload client and campus-host API/worker/one-Python-Kernel
  deployment. It separates frontend-only, service/Kernel and schema-migration
  paths and includes preview, production qualification, backup, restore and
  rollback stop conditions.
- Added a documentation regression for current paths, release identities, CLI
  boundaries, relative links and forbidden destructive/secret-sourcing
  commands. README, Cloudflare deployment reference and HANDOFF now link to the
  operator runbook.
- Original untracked POP trees remain untouched. M15, reverse LCFS,
  registration, a browser Kernel and infrastructure redesign have not started.
- Role-separated adversarial review found two Minor copy/paste hazards: a fake
  source path and a scalar Compose command prefix. Fix `c909fbe` removes both
  and adds regressions; 39 workflow and 53 Cloudflare release tests pass, all
  3,618 original checksums and the one-Kernel guard pass, and the canonical
  gfile remains `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- `OFL-OPS-004` is accepted at `cd99bcd` with zero open finding. No live or
  scientific state changed.

## 2026-07-18 - Dynamic PF topology, wider response and accepted live release

- Started critical task `OFL-RSP-004` from `de775a6`. Both Explorer modes now
  edit complete mirrored pairs or independent filaments within 2–16 current
  groups/32 filaments. Matching-point admission tracks topology, and the plot,
  diagnostics and artifacts expose the submitted coils and ordered currents.
- Expanded PF controls to at least ten M4 scales, ten percent of baseline
  current or `0.01`. The coupled distance `tau` retains the qualified
  `<=0.02` certificate; wider and high-risk states use a separate experimental
  exact operation and can fail without publishing old data.
- Detached adversarial review found three implementation issues, live release
  audit found two operational issues, and the final parity gate found one stale
  version binding. Repairs bind every result to the
  admitted case/hash/group order, require experimental artifacts, prove the
  independent topology path, preserve historical versioned artifact
  verification, deduplicate content-addressed backups and rotate a poisoned
  Pages asset namespace to web 1.3.1, and bind browser semantic parity to the
  current Kernel golden surface. No finding remains open.
- Complete local evidence reports 642 Python passes with one inherited FreeGS
  skip, 89 web unit passes, 617/617 bilingual messages, 58 Chromium passes and
  47 detached final re-review passes. All 3,618 original checksums, the
  one-Kernel guard and canonical gfile hash pass.
- A regenerated Kernel-1.2.0 parity corpus passes all eight responses and 887
  independently projected JavaScript semantic leaves; detached version-binding
  regressions pass 2/2.
- Verified all 42 historical live bundles, created and verified the 661-file
  `pre-rsp004-20260718T091020Z` backup, restored it into a fresh schema-4 root
  and completed an isolated exact solve in 76.95 seconds.
- Deployed service 1.4.0 / Kernel 1.2.0 image
  `openfusionlab-equilibrium-service:1.4.0-rsp004-r2` at image ID
  `sha256:6d4efb0976c2351fde2ea9876987918db6813d3a22a4772dfaaab3d0ca539331`.
  The existing cloudflared container was not recreated.
- Deployed web 1.3.1 bundle
  `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`.
  All 46 production assets match; the exact protocol passed in 82.83 seconds
  and four applicable production Chromium journeys passed in 294.94 seconds.
- `OFL-RSP-004` is accepted with explicit independent-asymmetric nonlinear,
  experimental GEQDSK, exact-X QPSI and single-host/M15 limitations. No
  registration, browser Kernel, reverse-LCFS expansion or M15 work started.
