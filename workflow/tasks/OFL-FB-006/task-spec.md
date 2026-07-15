# OFL-FB-006 — qualified PF-current response product contract

## Status and sequence

This is M7.  It follows accepted M6 and precedes every portable/browser core,
visual design, web deployment or domain configuration.  Its purpose is not to
invent a new equilibrium model: it makes the accepted bounded exact continuation
and the explicitly non-equilibrium frozen-source preview available through one
truthful, versioned, transport-neutral product contract.

Required workflow is:

```text
specification -> implementation -> independent/adversarial review -> repair -> acceptance
```

## Scope in

1. Define strict JSON-like requests and results for baseline selection, PF group
   deltas/absolute currents, preview, exact continuation, diagnostics, downloads
   and named failures.
2. Make M6-qualified exact continuation require the persisted supported-domain
   certificate; reject outside-domain/no-topology/nonconvergence requests without
   clipping or stale fields.
3. Provide an exact local response table for selected shape/critical observables
   using centered finite differences at `h` and `h/2`, with the M6 exact solver
   as truth.
4. Compare the frozen-source preview to exact response as a **model-form**
   discrepancy, never label preview as equilibrium and never require its
   derivative to equal the re-equilibrated derivative.
5. Verify zero-current identity, h/h2 behavior, path refinement, directional
   symmetry where appropriate, replay/determinism, failures, and all data
   provenance.
6. Measure and freeze runtime/memory work for preview, exact anchor, one exact
   local response endpoint, and an exact GEQDSK export on the reference machine.
   This measurement is an explicit gate before M8 browser-core work and a user
   deployment decision.

## Scope out

- No expanded current domain, current clipping, new physical closure, current
  circuits, time evolution, walls, generic free-boundary solver or topology
  branch selection.
- No TypeScript/WebAssembly/browser implementation, UI, Figma, website or
  Cloudflare deployment.
- No automatic fallback from exact failure to preview or previous result.

## Frozen scientific contract

- M6 model is `solovev_free_boundary_fixed_ip_paxis`, COCOS 3,
  `psi=Phi_p/(2*pi)`, R-fastest GEQDSK serialization, signed current and all
  Stage-2.5/M5/M6 signs/normalization unchanged.
- Exact requests are members of the persisted M6 ellipsoid only.  Use the
  existing derived representation-roundoff allowance but never enlarge the
  mathematical radius.
- Preview result: `model=frozen_source_preview`, `is_equilibrium=false`,
  `geqdsk_export_allowed=false` always.
- Exact result: `is_equilibrium=true` only after every M5/M6 gate; GEQDSK is
  allowed only through its evidence-bound writer.

## Observables and response definitions

At minimum publish, when defined: axis `(R,Z)`, limiting X `(R,Z)`, flux span,
LCFS area/perimeter, inner/outer midplane intersections, elongation and upper/
lower triangularity.  Every value records units/normalization and a validity
status; undefined topology produces a named failure rather than NaN.

For current group `k`, define exact centered estimates

\[
D_h y_k = \frac{y(I_0+h s_k e_k)-y(I_0-h s_k e_k)}{2 h s_k},
\]

where `s_k` is the frozen per-group M6 scale.  `h` and `h/2` are explicit
dimensionless response radii strictly inside 0.02.  The reported truncation
indicator is `abs(D_h-D_h2)/max(abs(D_h2), scale_y)`; it is not an assertion of
strict second-order behavior across a nonlinear moving-boundary problem.  A
one-sided response may be recorded only if the corresponding opposite exact path
fails and is labelled unavailable, never silently substituted.

`scale_y` is dimensionally implemented through the actual response effect at
the `h` step.  Effects below `1e-10*max(abs(y_anchor),1)` are classified as
numerically insignificant and audited with an absolute-effect ratio; larger
effects use relative derivative disagreement.  On an enforced up/down-symmetric
branch, `axis_Z` is a known symmetry-zero response and is always placed in the
absolute-effect category.  This prevents division by root noise without hiding
the absolute discrepancy.

A successful production response additionally requires
`max(h_h2_scaled_difference) < 0.05` over every requested observable and group.
The value `0.05` is a frozen qualification ceiling above the previously
observed 4.44% maximum; it is not a convergence-order claim.  Equality with or
exceedance of the ceiling is `failed_validation:response_consistency`, with no
derivative payload published.

The preview-vs-exact quantity compares values at identical currents and is named
`model_form_difference`, not preview error or equilibrium residual.
Every qualified artifact stores the four exact endpoint observables, four
same-current frozen-source observables and their named preview-minus-exact
differences.  Derivatives are reconstructed from those stored endpoint values.
Qualification is a full nonlinear replay; a trust-only reclassification of
previous derivative arrays is forbidden.

The exact-state preview anchor ID binds the domain certificate, exact state,
case/input identity, grids, plasma/coil/total fields, coil configuration,
baseline currents, critical-point seeds, limiting-X selection and source LCFS.
Changing any scientific input while retaining the ID must fail construction.

## Acceptance gates

- strict request/schema/version/group/domain validation;
- zero delta returns exact anchor identity and preview anchor equality under
  their respective contracts;
- exact h/h2 computations are completed by M6 continuation and obey all gates;
- no response is published if one required state fails; partial diagnostics are
  explicit and field payloads are absent on failure;
- exact response repeat/replay and response sign/value arrays are deterministic
  within declared serialization tolerance;
- frozen-source/exact discrepancy is reported and never used to authorize
  GEQDSK;
- benchmark evidence records platform, Python/dependency versions, grid,
  requested currents, wall time and peak RSS where observable for the
  exact-state preview, exact continuation, and evidence-bound exact GEQDSK
  build/write paths;
- raw checksum, M6 artifacts and canonical gfile remain unchanged;
- detached review has no open Critical/Major issue.

## Deployment-decision gate

M8 begins only after the owner receives the measured exact/preview workload and
selects an architecture.  The options must be presented with a recommendation:

1. static/no-server, if exact work fits a Web Worker latency/memory budget;
2. server-side exact compute, if it does not; or
3. hybrid static preview plus explicit asynchronous server exact solves.

No web-core code may be committed before that confirmation.  On 2026-07-16 the
owner selected one Python scientific kernel on a local containerized server,
with Cloudflare static delivery/DNS/Tunnel and a thin browser client.  M7 records
that decision but does not implement the server or browser.
