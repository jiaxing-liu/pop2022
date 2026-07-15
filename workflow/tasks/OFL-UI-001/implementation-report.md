# OFL-UI-001 — implementation report

## Implemented outcome

M10 freezes an accessible, scientifically honest product language for the
OpenFusionLab public site and Equilibrium Explorer.  It includes semantic
tokens, information architecture, journeys, chart grammar, complete truth and
failure states, representative accepted-Kernel fixtures, responsive
code-native compositions, deterministic browser evidence and automated plus
manual accessibility checks.

The composition is intentionally disposable design evidence.  It has no API
client, authentication, storage, download implementation or scientific
algorithm.  M11 must implement this contract against the accepted local service
and the one Python Kernel.

## Traceability

| Requirement | Artifact | Evidence |
|---|---|---|
| Information architecture, journeys and state matrix | `design/PRODUCT_CONTRACT.md` | every route, state, action and consequence is enumerated |
| Semantic design system | `design/tokens.json`, generated `prototype/tokens.css` | token-reference and WCAG contrast tests |
| Scientifically honest representative data | `design/fixtures/explorer-states.json` | fixture-to-accepted-Kernel golden regression |
| Home and Explorer compositions | `design/prototype/` | 16 deterministic screenshots at four target widths |
| Preview/exact/failure truth | banners, plot labels, diagnostics and export variants | exhaustive state and export-eligibility tests |
| Scientific display contract | plot SVG, signed current controls, convention panel | COCOS 3, `psi=Phi_p/(2*pi)`, R/Z, equal-aspect and full-precision regressions |
| Accessibility and reflow | semantic HTML/CSS plus local variable fonts | keyboard, 44 px target, reduced-motion, overflow, contrast and axe checks |
| Human visual review | `design/evidence/MANUAL_REVIEW.md` | all 16 rendered compositions inspected and defects recorded |

## Immutable implementation

- Base: `2a5a8df7fd55a1716975adc7bbe99407cb97d1fb`
- Specification: `7fc8bfc`
- Implementation: `260ab2fc7fcb1371f8a275cc5403c7efb4abdd11`
- Screenshot aggregate digest:
  `152ed251bc9671917e8a76b8d1b52965a73a73ee61a5a9ef39c433b2d1a02dc6`

## Reproducible environment

- Node.js 24.18.0 and npm 12.
- `@playwright/test` 1.61.1 and Chromium build 1228 / Chrome for Testing
  149.0.7827.55, stored only in the ignored project-local browser cache.
- `axe-core` 4.12.1.
- Fontsource Instrument Sans Variable and JetBrains Mono Variable 5.2.8;
  fonts are repository-local and issue no runtime request.
- All versions are pinned by `design/package-lock.json`; the prototype makes no
  external network request.

## Validation results

| Command | Result |
|---|---|
| `npm --prefix design run validate` | 15 passed in 29.3 s |
| `npm --prefix design run capture` twice | identical 16-file dimensions and hashes |
| `python3 scripts/check_single_kernel_architecture.py` | passed; one Python Kernel, no browser solver, exact concurrency one, crosswalk 45 |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed |
| `sha256sum output/symmetric_baseline/gfile` | unchanged `878f3331...76c78b5` |
| `git diff --check` | passed before implementation commit |

The browser validation covers home and Explorer at 1440x1024, 1024x1366,
390x844 and 720x900 reflow; preview, queued/running/cancelling/cancelled,
timeout/interrupted, exact success/warning, non-convergence, topology,
validation, offline, version mismatch, stale and integrity states; token
synchronization, fixture identity, screenshot integrity, document overflow,
export gating, preview/exact distinction, failure overlays, signed precision,
mobile truth, keyboard/touch semantics, reduced motion, local-only requests and
axe scans.

## Implementation-time falsification and repair

Manual and automated inspection found and corrected five defects before this
immutable implementation was submitted for detached review:

1. Muted and accent text had 3.77:1 and 3.89:1 contrast; semantic colors were
   darkened and explicit contrast checks added.
2. Long signed coil currents clipped in the desktop rail; layout widths and a
   scroll-width regression were corrected.
3. SVG failure overlays remained hidden because the boolean property did not
   remove the SVG attribute; attribute toggling and a visible-overlay test were
   added.
4. Tablet home vertically centered into excessive whitespace; the breakpoint
   now uses intentional fixed padding.
5. Integrity failure reused a benign preview plot label; it now says
   `Unverified prior geometry` with an anti-masquerade regression.

## Review handoff

Review the immutable commit
`260ab2fc7fcb1371f8a275cc5403c7efb4abdd11` in a detached worktree.  Attack
truth/status/export contradictions, stale or prior geometry that resembles a
new result, units/sign/precision/convention loss, R/Z/aspect mistakes, extreme
content and all responsive widths, keyboard/focus/touch/reduced-motion behavior,
forced colors and JavaScript failure, deterministic evidence integrity and any
path that could turn this static composition into a second scientific Kernel.
Do not repair findings during the review pass.

## Boundary

M10 does not implement the production site, browser persistence, deployment,
Cloudflare, a second Kernel, or any change to equations, normalization, signs,
COCOS, `2*pi`, source checksums, accepted results or the canonical gfile.
