# UI design and validation

## Product character

The explorer should feel like a precise scientific instrument with calm editorial
craft, not a generic dashboard or a decorative tokamak poster. The primary visual
hierarchy is:

1. physical model and solve status;
2. equilibrium geometry and flux field;
3. input controls and frozen conventions;
4. quantitative diagnostics and residuals;
5. export/provenance actions.

Beauty is judged together with truthful communication. A polished plot that hides
non-convergence, units, topology, or model limitations is a failed design.

## Design-first workflow

1. Freeze user journeys and representative datasets, including failure cases.
2. Use `figma:figma-generate-library` with `figma:figma-use` to establish tokens,
   themes, component variants, typography, spacing, grids, chart colors, focus
   states, and responsive constraints.
3. Use `figma:figma-generate-design` with `figma:figma-use` to compose full
   explorer screens from that library. Add motion skills only for intentional,
   reduced-motion-safe transitions.
4. Perform an adversarial Figma review before choosing implementation details.
5. Implement coded components/stories and compare screenshots to the approved
   compositions at pinned viewports.
6. Test behavior, accessibility, scientific legibility, performance, and visual
   regression; repair and re-review before acceptance.

The current environment exposes Figma design/library skills. A plugin named
Opendesign has not been verified as installed. At M6 intake, search the available
plugin catalogue and evaluate the exact package; never substitute a similarly
named tool or claim it was used.

## Required design system surfaces

- semantic color roles for flux, LCFS, matching surface, axis, X point, coils,
  success, caution, failure, and disabled data;
- numeric typography with clear minus signs, exponents, tabular alignment, and
  sufficient distinction among `R`, `Z`, psi, q, and current units;
- form fields with value, unit, valid range, source/default, error, and reset state;
- solver status with progress, cancellation policy, elapsed time, convergence,
  warnings, and stale-result labeling;
- plot controls that do not obscure the data and remain keyboard operable;
- diagnostic tables, downloadable artifacts, provenance, and convention panels;
- compact mobile disclosure without removing scientific status or units.

## View and state matrix

At minimum design and test:

| Dimension | Required cases |
|---|---|
| Viewport | 1440px desktop, 1024px tablet, 390px mobile, 200% zoom/reflow |
| Data | symmetric, asymmetric, high elongation, non-unit triangularity, invalid |
| Solve | pristine, edited, solving, success, warning, non-converged, hard error |
| Theme | chosen production theme plus any supported alternate theme |
| Input | mouse, keyboard-only, touch-sized targets, reduced motion |
| Content | long localized labels, high precision, negative current, multiple X points |

## Validation stack

- component behavior and variants in an isolated component environment;
- Playwright end-to-end tests for critical journeys;
- deterministic `toHaveScreenshot()` comparisons in a pinned browser/OS/font
  environment, with human review of every changed baseline;
- automated axe checks plus manual keyboard, focus, semantics, zoom, and contrast;
- WCAG 2.2 AA as the target unless a stricter requirement is approved;
- Python-oracle comparison for every plotted/downloaded physical quantity;
- human aesthetic review against tokens, hierarchy, alignment, rhythm, density,
  legibility, and intentionality.

Screenshot stability is controlled by pinning the environment, waiting for fonts
and animation settlement, masking timestamps/cursors, using deterministic data,
and never solving nondeterministically during baseline capture.

## Visualization truth rules

- Preserve equal physical aspect where geometry is interpreted spatially.
- Label axis directions and units; do not silently normalize in the view layer.
- Use distinguishable line style/marker/label in addition to color.
- Show axis, X points, LCFS, matching surface, and PF coils with explicit legend
  semantics and accessible text equivalents.
- Make failed/non-converged results visually unmistakable and prevent export as a
  successful equilibrium.
- Expose numerical residuals, condition/rank diagnostics, model name, solver
  version, and convention summary near the result.
- Keep underlying CSV/JSON/GEQDSK downloads traceable to the same result ID shown
  in the UI.

## Acceptance

UI work cannot pass from screenshots alone. It requires functional tests, visual
diffs, accessibility evidence, responsive evidence, scientific parity, and a
fresh-context adversarial review with zero open critical/major findings.
