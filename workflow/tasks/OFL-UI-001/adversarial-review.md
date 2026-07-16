# OFL-UI-001 — detached adversarial review

## Verdict

**REPAIR_REQUIRED.**  The implementation is visually strong and its existing
15 tests reproduce, but five contract defects remain: four Major scientific-
truth/product-state gaps and one Minor provenance interaction gap.  No frozen
physics or accepted artifact was changed during review.

## Review identity and isolation

- Reviewed ref: `260ab2fc7fcb1371f8a275cc5403c7efb4abdd11`.
- Base ref: `2a5a8df7fd55a1716975adc7bbe99407cb97d1fb`.
- Mode: detached HEAD worktree at `/tmp/ofl-m10-review.XJ0n9p`.
- Reviewer role: read-only scientific-truth, UI/accessibility and product-
  contract adversarial review.
- The detached tree had no tracked change before or after review.  Its ignored
  dependency/browser links were removed after the browser attacks.

## Reproduction and attacks

| Attack | Result |
|---|---|
| `npm --prefix design run validate` at reviewed ref | existing suite reproduced: 15 passed in 29.3 s |
| Scope/diff audit | design-only; no API, browser Kernel, science or deployment implementation |
| Frozen coordinate-to-pixel derivation | disproved the exact plot geometry; see F001 |
| Signed coil count | disproved plot polarity; see F001 |
| Warning/failure DOM extraction | exposed prior/current diagnostic ambiguity; see F002 |
| Kernel capability cross-check | only `symmetric_baseline` is canonical; see F003 |
| JavaScript disabled | empty `main`; see F004 |
| Forced colors/reduced motion | content and non-color line/marker distinctions remained readable; no finding |
| Dependency/runtime boundary | Playwright, axe and fonts remain design-only; no external request or solver import |
| Original checksums/canonical gfile | implementation evidence remains unchanged; no review edit |

## Findings

### OFL-UI-001-F001 — Major — open

**Exact-state geometry and coil signs contradict the accepted fixture.**

The plot rectangle maps `R=0.82..1.18` to SVG `x=78..542` and
`Z=-0.18..0.18` to `y=544..54`.  Independently applying that mapping gives:

| Feature | Expected pixel | Drawn pixel | Error |
|---|---:|---:|---:|
| upper X y | 218.64 | 114 | -104.64 px |
| lower X y | 379.36 | 483 | +103.64 px |
| inner LCFS x at Z=0 | 245.50 | 169 | -76.50 px |
| outer LCFS x at Z=0 | 373.07 | 452 | +78.93 px |

The axis happens to agree at `(309.97,299.00)` versus `(310,299)`, which makes
the surrounding scale error less obvious.  `index.html` also renders four
positive and three negative coils, whereas the accepted fixture contains three
positive and four negative currents.  An exact-state screenshot with numeric
axes therefore makes false scientific statements even though fixture scalar
tests pass.

Required repair: generate only fixed display geometry from accepted-Kernel
coordinate copies using one explicit mapping, align coil polarity/count, and
test mapped X/axis/LCFS samples plus polarity under deliberate mutation.

### OFL-UI-001-F002 — Major — open

**Warning and failure diagnostics have no result/attempt provenance.**

The `nonconverged` banner reports an attempted residual of `2.78e-3` above the
`1.00e-8` gate.  In the same view the rail still reports `Maximum matching
error 1.5327286952835162e-9`, rank `7/7`, condition number and critical geometry
from the prior accepted result, under the unqualified heading `Diagnostics`.
The topology state behaves the same way.  The warning state says “Review the
warning and diagnostics first,” but the only warning-specific content is a
badge reading `1 warning`; no code, trust margin, affected field or action is
available.

Required repair: show attempted event evidence separately, label retained
values as prior qualified-result evidence, and render a concrete warning detail
with a recovery/review action.  Tests must fail if attempted and prior values
are mixed or a nonzero warning count lacks details.

### OFL-UI-001-F003 — Major — open

**The selector implies unsupported exact-compute cases.**

The Explorer enables `Asymmetric baseline`, `High elongation`, and `Non-unit
triangularity`, but Kernel v1 binds one canonical input,
`reference/inputs/symmetric_baseline.json`; every kernel v1 golden uses that
case ID.  A user can reasonably infer that choosing any offered item supports
the same preview/exact journey, which the accepted service cannot provide.

Required repair: expose only the qualified baseline as selectable in the first
release, or disable and visibly label non-compute reference examples.  Derive a
testable UI capability list from the accepted Kernel contract rather than a
marketing-only option list.

### OFL-UI-001-F004 — Major — open

**Initialization failure has no visible composition.**

With JavaScript disabled, both page containers retain `hidden`; `main.innerText`
is empty and only the global header/footer remain.  A failed fixture fetch also
reaches `main().catch`, which changes an invisible dataset and writes only to
the console.  This omits the specified loading/failure state and leaves M11
without a frozen recovery composition.

Required repair: provide initial loading status, a `<noscript>` recovery
surface, and a visible accessible fixture-load failure with retry/reload
guidance.  Browser tests must disable JavaScript and abort the fixture request.

### OFL-UI-001-F005 — Minor — open

**A truncated result ID cannot be copied.**

The contract permits visual truncation only with the full accessible value and
a copy action.  The prototype supplies the accessible value/title but no copy
control.  Title text is not a dependable touch workflow, and manual selection
can copy the shortened text rather than the immutable identity.

Required repair: add a named 44 px copy control that copies the complete result
ID, gives non-disruptive confirmation and is covered by keyboard/clipboard
testing.

## Checks that did not produce findings

- Preview, stale, integrity and exact export eligibility remained internally
  consistent in the tested states.
- Full signed numeric input strings did not clip at the target desktop width.
- Four responsive widths had no document-level horizontal overflow.
- Critical plot distinctions retain dash/marker/text redundancy in forced
  colors, and reduced-motion duration remained effectively zero.
- `GEQDSK independently readable` is literally supported by two-reader external
  compatibility; the existing QPSI limitation still needs to remain explicit
  in production content.

## Re-review requirements

Commit repairs and executable regressions, then review that new immutable ref
in a new detached worktree.  Re-run each original failing attack, inspect the
new screenshots rather than auto-accepting hashes, confirm no browser science
was introduced, and recheck original checksums plus canonical gfile.

## Repair re-review result

The final detached re-review of
`2857438c4a7b9c4f26036997bff5353846e53f45` satisfied those requirements.
All 20 design tests passed in 32.6 s, the five original attacks are now direct
regressions, accepted plot-source hashes and the single-Kernel architecture
passed, and all 18 screenshots retained aggregate digest
`28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c`.

A deliberate negative-current/positive-label mutation failed before the final
pass, closing the common-source polarity loophole found during re-review.  The
review worktree had no tracked change after restoration.  Original source
checksums and canonical gfile were rechecked in the authoritative main
workspace because those ignored source/output trees are intentionally absent
from a detached Git checkout; both remained unchanged.

Final re-review verdict: **READY_FOR_ACCEPTANCE; no open finding.**
