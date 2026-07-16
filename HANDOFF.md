# Current handoff

## Current milestone

M10 `OFL-UI-001` is acceptance-tested.  The accessible product contract,
semantic design system and responsive public-home/Explorer compositions are
frozen after detached adversarial repair.  M11 thin site and API-backed Explorer
is active next.  No browser scientific implementation exists or is authorized.

## Branch and refs

- Current integration branch after handoff: `main`.
- Accepted predecessor: `local-service-v1-accepted`
  (`2a5a8df7fd55a1716975adc7bbe99407cb97d1fb`).
- M10 specification: `7fc8bfcfefcadd670cf52f836b673989cf3f0035`.
- Reviewed implementation: `260ab2fc7fcb1371f8a275cc5403c7efb4abdd11`.
- Primary repair: `06b090b59fcafd3b218b16b3a170f0734113eb92`.
- Final repair/hardening: `2857438c4a7b9c4f26036997bff5353846e53f45`.
- Acceptance-tested ref: `6a1b54fb31f4ab51abd6748318d0249ec7c53aae`.
- Acceptance tag after final evidence: `product-design-v1-accepted`.

## Completed

- Frozen information architecture, user journeys, product truth rules, chart
  grammar, responsive behavior, semantic tokens and WCAG 2.2 AA target.
- Added deterministic code-native home and Explorer compositions for desktop,
  tablet, mobile and 200-percent reflow.
- Added exact success/warning, preview, queue/run/cancel, non-convergence,
  topology, validation, offline, stale, version, integrity, initialization,
  no-script and fixture-failure states.
- Bound the numeric Explorer plot to content-addressed accepted flux, LCFS and
  matching samples with one explicit R/Z mapping.  PF polarity is derived from
  the sign of accepted current and shown only as a key because coil positions
  are outside the plot window.
- Kept attempted-run diagnostics separate from explicitly labelled retained
  prior-result evidence; warnings expose code, value, gate and action.
- Limited the first-release case control to Kernel-v1-qualified
  `symmetric_baseline`.
- Added full result-ID copy, deterministic screenshot generation, local fonts,
  Playwright browser regressions, axe smoke checks and manual visual evidence.
- Kept equations, COCOS 3, signs, normalization, `2*pi`, qualified domain,
  original sources, accepted outputs and canonical gfile unchanged.

## Tests

```text
Local M10 design suite
20 passed in 32.8 s

Detached final repair at 2857438
20 passed in 32.6 s; tree clean after mutation restoration

PF1 polarity fault injection
targeted regression failed as required

Deterministic evidence
18 PNGs plus manifest byte-identical across consecutive captures
aggregate 28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c

Complete repository
437 passed, 1 skipped in 613.64 s

Original source checksums
PASS

Canonical gfile
878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5

Architecture
one Python Kernel true; browser scientific rewrite false; exact concurrency 1
```

The one skip is the inherited FreeGS 0.8.2 critical-point environment bound to
Python 3.12/NumPy 1.26.

## Adversarial findings

- F001 resolved: exact plot coordinates and all seven PF signs now derive from
  accepted scientific values.  Re-review fault injection closes the former
  common-source polarity-test loophole.
- F002 resolved: attempted failure/warning evidence cannot be confused with
  prior qualified diagnostics.
- F003 resolved: unsupported paper cases are not advertised as first-release
  compute choices.
- F004 resolved: loading, no-script and fixture-load failure never leave a
  blank or result-like main region.
- F005 resolved: the visually truncated result identity has a keyboard/touch
  copy action for the complete immutable value.
- Open Critical: 0. Open Major: 0. Open Minor: 0.

## Design/tool provenance

- Playwright 1.61.1, Chromium build 1228 / Chrome 149.0.7827.55, axe-core
  4.12.1 and Fontsource 5.2.8 are project-local design/test dependencies.
- Official Figma skills were installed but no Figma MCP capability was callable
  in this session.  No exact trusted Opendesign package was available.  The
  accepted fallback is auditable code-native design source; no unavailable tool
  is claimed as used.
- Image generation was intentionally not used because the scientific chart and
  interface primitives must remain code-native and mutation-testable.

## Known limitations and release blockers

- M10 is design evidence, not the M11 production application.  Controls do not
  call the service, authenticate, persist, import or download artifacts.
- Kernel v1 currently qualifies one interactive case.  Other paper cases remain
  documented validation evidence.
- The exact-X GEQDSK Q endpoint remains the explicit last-interior hold.
- The campus desktop is still one availability domain.  M14/M15 require a
  physically separate backup target, schedule, secret rotation and host-loss
  restore exercise.
- Cloudflare Pages/Tunnel/DNS and production credentials remain untouched.
- Raw POP source directories/PDF are expected untracked workspace inputs and
  must never be staged, moved, edited or deleted.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, qualified domain, preview/equilibrium labels or failure semantics.
- The single independently callable Python scientific Kernel without a reviewed
  ADR and new scientific qualification.
- M10 truth-state hierarchy, explicit units/signs, prior/current evidence
  distinction and `symmetric_baseline` capability boundary without a new
  accepted contract.
- Secret values: never print, commit, log, embed in browser assets or downloaded
  cases.  Do not read `.env` before the explicit M14 deployment task.

## Next recommended milestone

Start M11 on a dedicated branch from `product-design-v1-accepted`:

1. specify the production static-site toolchain and API/client boundary before
   product code;
2. implement public home/model/guide/format routes and the protected Explorer
   against the accepted M9 API, reusing M10 tokens/components;
3. keep preview synchronous/non-equilibrium and exact work asynchronous with
   truthful queue/failure/stale states;
4. render server-returned arrays only; do not port coefficients, Green
   functions, matching, continuation, Q or GEQDSK into browser code;
5. complete detached security, scientific-transport, accessibility, responsive
   and visual review before M12 import/export/history begins.

M11 does not deploy Cloudflare.  M12 adds server-generated downloads and local
history; M13 performs cross-browser/parity/visual qualification; M14/M15 deploy
and independently accept the release.
