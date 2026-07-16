# OFL-QA-001 — implementation report

## Implemented outcome

M13 now binds the thin browser to live Python Kernel evidence and qualifies the
same core product journeys in pinned Chromium, Firefox and WebKit.  It adds no
browser scientific implementation: the only equilibrium source of truth is
still the independently callable server-side Python Kernel.

The implementation:

- regenerates eight full live Kernel responses and real artifact bundles,
  compares 858 semantic leaves with frozen Python projections, validates every
  artifact byte/hash and falsifies COCOS, sign and R/Z-order mutations;
- closes a shared TypeScript-fixture error that incorrectly equated the
  accepted coupled-domain input scale with the Python preview model's distinct
  per-group trust radii;
- route-splits Explorer, response validation, data verification and artifact
  packaging so public pages do not eagerly fetch scientific-client modules;
- validates rectangular `[Z,R]` transport dimensions, monotonic axes, matrix
  shapes, group uniqueness and current-vector lengths before rendering;
- runs common navigation/authentication, live Python preview, exact/stale/
  failure/cancel, verified data/import/history/GEQDSK, accessibility, keyboard,
  reflow and visual journeys across three engines;
- records exact build bytes and pinned Chromium timing/heap evidence against a
  committed immutable budget file;
- provides one release command, `python scripts/run_browser_qualification.py`,
  whose default also runs the complete Python repository and original-source
  checksum gate.

## Immutable implementation

- Accepted M12 base: `9d8f3b945687797c1fb0b9fd010b87d122626a9a`.
- M13 specification/amendment: `504f7c7`, `b377b94`.
- Feature implementation: `92df782`.
- Canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- COCOS 3, flux/current/F/q signs, normalization, `2*pi`, current-domain
  certificate, Python algorithms and accepted scientific outputs are unchanged.

## Environment

- Python 3.14.4; Node.js 24.18.0; npm 12.0.1.
- `@playwright/test` 1.61.1 with project-local Chromium/Firefox revisions.
- WebKit 26.5 from the exact official
  `mcr.microsoft.com/playwright:v1.61.1-noble` image, digest
  `sha256:5b8f294aff9041b7191c34a4bab3ac270157a28774d4b0660e9743297b697e48`.
- axe-core 4.12.1, FreeQDSK 0.5.2 and eqdsk 0.8.0; all validation-only.
- WebKit normal replay mounts the repository read-only and writes only its
  explicit report directory. A tiny read-only static SPA server avoids Vite's
  validation-time `.vite-temp` write.

## Direct validation before review

| Gate | Result |
|---|---|
| live Kernel/browser semantic parity | 8 responses, 858 semantic leaves, all bundles and mutations passed |
| browser unit | 65 passed across 13 files |
| production build | eager JS 251,570 B raw / 78,969 B gzip; all frozen byte budgets passed |
| Chromium + Firefox qualification | 15 passed, no core-journey skips |
| official-container WebKit qualification | 7 passed with repository read-only |
| existing strict Chromium suite | 41 passed in 1.4 min; strict screenshots unchanged |
| service boundary | 62 passed |
| external GEQDSK | 13 passed; 64 unrelated tests deselected |
| original inputs | all 3,618 checksum entries passed |
| visual review | all six new desktop/mobile project-specific images inspected; hierarchy, truth, plot orientation and overflow consistent |

Pinned local runtime evidence after warm browser binary and cold page contexts:

| Measurement | Observed | Budget |
|---|---:|---:|
| Home DOMContentLoaded p95 | about 42 ms | <= 750 ms |
| Home FCP p95 | about 152 ms | <= 1000 ms |
| input event to preview dispatch p95 | about 199 ms | <= 250 ms |
| preview response to newest state visible p95 | about 24 ms | <= 750 ms |
| exact admission to visible queued/running | about 81 ms | <= 750 ms |
| verified ZIP / strict import / history | about 71 / 29 / 8 ms | each <= 2000 ms |
| workflow heap after / growth | about 10.6 MiB / negative after GC | <= 128 MiB / <= 32 MiB |

The accepted scientific solve time is reported separately and is not included
in UI timing: the live run measured approximately 49 s for exact-GEQDSK, 13 s
for forward and sub-second prepared preview/exact reuse in this corpus run.

## Implementation-time findings

1. The generated AJV standalone module is browser-bundle compatible but Node 24
   refuses direct ESM import because an AJV helper contains `require`. The
   independent Node parity checker therefore compiles the same hash-bound frozen
   schema directly; browser unit/E2E tests still execute the generated module.
2. Real Python preview diagnostics use model trust radii smaller than the M6
   accepted coupled-domain input scales. The old TS-only fixture made them
   identical and caused the client to reject a real, valid Kernel response. The
   invalid equality was removed; ordered length/shape remains validated and a
   live-response plus focused unit regression now protects the boundary.
3. Axe found `aria-label` on a generic progress element. It is now a real
   `progressbar` with min/max/current value.
4. Vite preview writes a temporary config module and cannot run under a fully
   read-only container mount. The qualification-only read-only static server
   provides deterministic SPA fallback without changing production code.

## Review handoff

Review immutable feature ref `92df782`. Attack live-corpus provenance and
semantic coverage, transport dimensions/sign mutations, service transitivity,
cross-browser skip/report claims, snapshot truth, full A/AA axe scope, route
loading, timing instrumentation, heap collection, read-only WebKit execution
and the one-command gate. M14 deployment and `.env` access are not present.
