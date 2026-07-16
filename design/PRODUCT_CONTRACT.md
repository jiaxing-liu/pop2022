# OpenFusionLab product design contract

## Information architecture

The public site has four intentionally small areas: **Home** explains the
experiment, **Model** freezes equations/conventions/limits, **Guide** explains a
truthful solve journey, and **Formats** documents JSON/CSV/NPZ/GEQDSK.  The
authenticated **Explorer** is a finite-capacity scientific instrument, not a
general account dashboard.  Authentication gates exact computation, not public
scientific documentation.

Within Explorer the reading order is immutable:

1. model identity and truth/solve status;
2. R-Z geometry and accessible plot summary;
3. signed inputs, explicit units and qualified ranges;
4. convergence, critical-point, convention and provenance diagnostics;
5. exports tied to the visible exact result ID.

## Core journeys

| Journey | Entry | Essential truth | Completion |
|---|---|---|---|
| Learn | Home | model is Solov'ev, bounded and experimental | model/limits understood |
| Explore | accepted example | zero-delta preview is still labelled non-equilibrium | controls and plot understood |
| Edit | signed PF current | preview is fast frozen-source superposition | delta and stale state visible |
| Solve | exact action | one local Python Kernel, queued and cancellable | qualified success or explicit terminal failure |
| Inspect | visible result | units, COCOS, residual, rank, condition, warnings | provenance is auditable |
| Export | qualified result | action binds to visible result ID/hash | local artifact is downloaded |
| Recover | offline/version/failure | old data never impersonates current success | retry/reduce/reset guidance is clear |

Kernel v1 exposes only the accepted `symmetric_baseline` as an interactive
reference case.  Asymmetric, high-elongation and non-unit-triangularity paper
reproductions remain public validation material, not selectable exact-compute
capabilities, until a later Kernel contract explicitly qualifies them.

## Component and state matrix

| Surface | Required variants | Invariants |
|---|---|---|
| Truth banner | preview, queued/running, success, warning, terminal error, stale | eyebrow + consequence + export eligibility are textual |
| Current field | default, edited, invalid, read-only, focus | sign, value, unit, range and reset remain visible |
| Job control | request, queued, running, cancelling, terminal | cancellation and elapsed/queue state are explicit |
| Plot | preview, stale, exact, invalid/topology overlay | equal aspect; R/Z labels; line/marker/label redundancy |
| Diagnostics | nominal, warning, failure, collapsed mobile | residual/rank/condition/result identity never disappear |
| Artifact row | eligible, generating, blocked, hash failure | file belongs to the visible result ID |
| Navigation | desktop, tablet, mobile, keyboard focus | skip link and protected/public distinction remain clear |
| Initialization | loading, no-script, local-fixture failure | visible status/recovery; no empty main or implied result |

## Content rules

- Use “exact equilibrium” only after scientific and artifact qualification.
- Use “Frozen-source preview” and “Not an equilibrium” together for every
  superposition preview, including zero delta.
- Show signed normalized quantities in tabular mono. Never replace a minus with
  color, arrows or polarity labels alone.
- Errors lead with consequence, retain diagnostics, then provide a recovery
  action. They do not say “something went wrong.”
- Long IDs may truncate visually only when their full accessible value and copy
  action remain available. Scientific values and units do not truncate.
- A numeric equilibrium plot may use only content-addressed accepted display
  samples.  One explicit linear mapping places flux contours, LCFS, matching
  surface, axis and X points.  PF polarity may be a clearly labelled key when
  physical coil locations are outside the field window; it must not invent
  apparent positions.
- The site does not foreground a person; provenance names code, model, versions,
  source paper and result identity.

## Responsive contract

- Desktop uses a controls / plot / diagnostics instrument grid.
- Tablet moves diagnostics below the plot but keeps solve truth above both.
- Mobile becomes one reading column: status, plot, controls, diagnostics,
  provenance/exports. Secondary details may use native disclosure; truth,
  warnings, units, result identity and export eligibility never collapse away.
- The 720 px evidence viewport represents desktop content reflow at 200 percent.
  There is no horizontal document scroll and no hover-only information.

## Visual rationale

Warm mineral neutrals distinguish the editorial shell from the dark R-Z plotting
well. Deep teal is reserved for product identity and intentional actions; amber,
red and green are semantic, sparingly used, and always paired with text/shape.
Instrument Sans provides an open humanist voice while JetBrains Mono preserves
signs, exponents and column alignment. Subtle borders and almost-flat surfaces
keep the plot and state hierarchy ahead of decorative chrome.

## Provenance

- Instrument Sans and JetBrains Mono assets are installed project-locally from
  Fontsource 5.2.8; both packages declare SIL Open Font License 1.1.
- Playwright 1.61.1 (Apache-2.0) and axe-core 4.12.1 (MPL-2.0) are development-
  only validation dependencies. They are not shipped as scientific runtime code.
- Official Figma Codex skills were installed from `openai/skills` commit
  `49f948faa9258a0c61caceaf225e179651397431`, but no Figma MCP was callable in
  this session. No Figma artifact is claimed.
