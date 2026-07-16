# M10 manual design and accessibility evidence

## Review environment

- Date: 2026-07-16 (Asia/Shanghai).
- Renderer: Playwright 1.61.1, Chromium build 1228, Chrome for Testing
  149.0.7827.55, device scale 1, light color scheme, reduced motion.
- Fonts: project-local Fontsource 5.2.8 Instrument Sans Variable and JetBrains
  Mono Variable; no external font or asset request.
- Source fixture: accepted Kernel v1 exact/preview golden contracts. The static
  prototype performs no scientific calculation.

## Evidence inspected

All 18 viewport screenshots in `screenshots/` were inspected, not only compared
by checksum:

- Home: 1440x1024, 1024x1366, 390x844, and 720x900 reflow.
- Explorer preview: the same four viewports.
- Exact success, warning, non-converged, topology and artifact-integrity states
  at desktop.
- Campus-origin offline and stale-result states at mobile.
- Service/Kernel version mismatch at tablet.
- Local fixture-load failure at desktop and JavaScript-disabled recovery at
  mobile.

The final screenshot manifest records each exact dimension and SHA-256. Two
successive captures after the adversarial repairs produced byte-identical
manifest and PNG files with aggregate digest
`28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c`.

## Visual inspection

| Check | Evidence/result |
|---|---|
| First hierarchy | Model/truth banner precedes geometry, controls, diagnostics and exports at every Explorer width. |
| Scientific plot | R is horizontal, Z is vertical, physical aspect is equal, and accepted flux samples, LCFS, matching surface, axis and X points all use one explicit mapping. The coil row is explicitly a polarity key because physical coils lie outside the window. |
| Preview honesty | Coral banner, `Frozen-source preview`, `Not an equilibrium`, plot badge and disabled exact exports agree. |
| Success/warning | Exact label is explicit; warning remains amber and exportable without looking like ordinary green success. |
| Scientific failure | Red consequence banner and an in-plot prior-geometry overlay prevent an attractive stale plot from reading as a new equilibrium. |
| Integrity failure | Plot says `Unverified prior geometry`, overlay says `Download blocked`, and every artifact action is disabled. |
| Signed quantities | Minus and plus signs remain present in tabular mono; all seven full fixture current strings fit without horizontal clipping. |
| Long content | Model/version/result strings wrap or expose full accessible identity; values and units do not truncate. |
| Desktop rhythm | Three-column instrument grid makes the plot primary while signed inputs and evidence remain simultaneously readable. |
| Tablet rhythm | Hero no longer vertically centers into a large empty top field; Explorer moves evidence under the plot without losing status. |
| Mobile disclosure | Status, plot truth, units, current eligibility and result/export state remain in the single reading column. |
| 200% reflow | 720x900 composition reflows without document horizontal scroll or hover-only information. |
| Initialization | Loading, no-script and local-fixture failure surfaces remain explicit and never leave a blank or result-like main region. |
| Aesthetic character | Warm mineral canvas, restrained deep teal and dark plot well read as a scientific editorial instrument, not a generic admin dashboard or decorative tokamak poster. |

## Accessibility and interaction inspection

- Skip link is the first keyboard target, becomes visible on focus, and moves
  focus to main content.
- All visible buttons and selects are at least 44 by 44 CSS pixels at 390 px.
- Focus uses a non-clipped 2 px blue outline distinct from selection and error.
- Native labels name all inputs/selects; plot controls have explicit accessible
  names; SVG title/description and a text plot summary are present.
- Critical distinctions have textual labels and non-color shapes/dashes.
- At reduced-motion preference, transitions collapse to at most 0.01 ms.
- Automated axe found no serious or critical violation on home, preview, exact
  success, non-convergence, offline and validation compositions.
- Small-text semantic color pairs meet at least 4.5:1; the automated token test
  also checks representative canvas/surface/semantic/plot pairs.

## Defects found and corrected before immutable implementation review

1. Initial muted labels and accent glyphs failed AA at 3.77:1 and 3.89:1.
   Semantic tokens were darkened; axe and explicit contrast tests now pass.
2. The first desktop control rail clipped the last digits of long current values.
   The rail/grid were widened and a scroll-width regression checks every field.
3. SVG failure overlays remained hidden because the boolean property did not
   remove the SVG attribute. The implementation now toggles the attribute and a
   visible-overlay regression covers scientific failure.
4. The portrait-tablet home hero left excessive vertical whitespace. The
   tablet breakpoint now uses intentional fixed padding rather than viewport
   centering.
5. Artifact-integrity failure initially reused the preview plot label. It now
   says `Unverified prior geometry` and has a dedicated anti-masquerade test.

## Repairs made after detached adversarial review

1. Exact geometry and polarity were replaced with content-addressed coordinate
   samples from accepted Kernel artifacts.  A generator records all source
   hashes; browser code performs only a linear display mapping.  Tests compare
   selected LCFS/matching CSV rows, mapped axis/X/LCFS coordinates, and all
   seven current signs.
2. Failure diagnostics now label retained values as prior qualified-result
   evidence and separately show attempted event code, value, gate and action.
   The warning composition exposes `domain_margin_small`, its 2.8 percent
   margin, advisory threshold and PF4 review action.
3. The reference-case control exposes only the Kernel-v1-qualified
   `symmetric_baseline`; unsupported paper cases are not presented as compute
   choices.
4. Initial loading, JavaScript-disabled and fixture-load failure compositions
   were added with status/alert semantics, focus transfer and recovery text.
5. The full immutable result ID is now keyboard-copyable with an accessible
   44-pixel control and visible confirmation.
6. Instrument value boxes use deterministic square corners and evidence capture
   waits for local fonts and two paint frames.  Two complete recaptures are
   byte-identical; this change is display-only.

## Boundary

This is M10 design evidence, not the M11 application. Buttons do not call the
service, inputs do not solve physics, files are not downloaded, authentication
is not implemented, and no browser scientific Kernel exists here.
