# OFL-UI-001 — acceptance

## Decision

**PASS.**  The M10 product/design contract and deterministic code-native
compositions meet the frozen design-only scope.  All four initial Major and one
Minor adversarial findings are resolved; no Critical, Major or Minor finding is
open.

## Accepted state

- Branch: `codex/product-design-m10` (fast-forwarded to `main` after this
  record).
- Base: `local-service-v1-accepted` /
  `2a5a8df7fd55a1716975adc7bbe99407cb97d1fb`.
- Specification: `7fc8bfcfefcadd670cf52f836b673989cf3f0035`.
- Reviewed implementation:
  `260ab2fc7fcb1371f8a275cc5403c7efb4abdd11`.
- Primary adversarial repair:
  `06b090b59fcafd3b218b16b3a170f0734113eb92`.
- Final repair/hardening ref:
  `2857438c4a7b9c4f26036997bff5353846e53f45`.
- Acceptance-tested ref:
  `6a1b54fb31f4ab51abd6748318d0249ec7c53aae`.
- Acceptance tag: `product-design-v1-accepted` after final evidence commit.
- Canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md` and design/product contracts | pass |
| Implementation | code-native home/Explorer compositions, fixtures and 16 initial screenshots | pass, then blocked by review |
| Detached adversarial review | exact coordinates/signs, provenance, capabilities, initialization and result identity | four Major and one Minor found |
| Repair/re-review | final ref `2857438`, five executable regressions and polarity fault injection | pass; all findings resolved |
| Visual/accessibility | 18 manually inspected responsive/state screenshots, WCAG checks and deterministic recapture | pass |
| Repository | complete pytest, source hashes, canonical gfile and one-Kernel architecture | pass |

## Accepted behavior

- The public-home and Explorer compositions freeze hierarchy, responsive
  behavior, semantic tokens, chart grammar, truth states, accessibility and
  export-eligibility language for M11.
- Exact geometry is a content-addressed display copy of accepted artifacts.
  One explicit R/Z-to-SVG mapping places flux samples, LCFS, matching surface,
  axis and X points.  PF polarity is derived from accepted signed currents and
  is explicitly a key, not an invented coil position.
- Preview is always `Frozen-source preview` and `Not an equilibrium`; only a
  qualified exact state can look exportable.  Failure and stale states label
  prior geometry/evidence and never impersonate a current success.
- Attempted-run diagnostics and retained prior-result evidence are separate.
  Warning states expose code, value, gate/context and an action.
- Kernel v1 exposes only `symmetric_baseline` as a qualified selectable case.
- Loading, no-script and local-fixture failure have visible recovery states.
  The full result identity is keyboard-copyable with visible confirmation.
- The design prototype imports no scientific solver, calls no service, performs
  no unit/sign conversion and makes no external network request.

## Verification

```text
npm --prefix design run validate
20 passed in 32.8 s

detached ref 2857438: npm --prefix design run validate
20 passed in 32.6 s

PF1 negative-current / positive-label fault injection
focused source-truth test failed as required

npm --prefix design run capture (twice)
18 PNGs plus manifest byte-identical
aggregate 28b503e2062bb14986e4d98c9b242cd67a10cb065c4d0c5a201b4a85ef5ab63c

python -m pytest -q
437 passed, 1 skipped in 613.64 s

python3 scripts/check_single_kernel_architecture.py
PASS: one Python Kernel; browser scientific rewrite false

sha256sum -c --quiet reference/original_checksums.sha256
exit 0
```

The one skip is the inherited FreeGS 0.8.2/Python 3.12/NumPy 1.26 environment
constraint, not an M10 failure.

## Accepted limitations

- This is design evidence, not the M11 production application.  Controls do not
  call the API, generate files, authenticate or persist cases.
- The first interactive contract has one qualified canonical case.  Other paper
  reproductions remain validation material until a later Kernel contract
  explicitly qualifies them.
- Exact-X GEQDSK Q retains the documented last-strictly-interior hold and must
  remain visible in product limitations.
- Rebuilding the plot fixture requires the accepted ignored
  `output/symmetric_baseline/matching_surface.csv`; its expected SHA-256 is
  embedded and checked before use.

## Explicitly not completed

- No production website, API integration, authentication, IndexedDB, export,
  Cloudflare, DNS, Tunnel or deployment was implemented.
- No TypeScript/WASM/Pyodide or second scientific Kernel was created.
- No physical convention, accepted solver code, original source, reference
  output, qualified current domain or canonical gfile was changed.

## Successor

M11 implements the thin static site and Explorer against the accepted M9 API
and this accepted M10 design contract.  The browser remains a transport and
visualization client; every scientific result continues to come from the single
server-side Python Kernel.
