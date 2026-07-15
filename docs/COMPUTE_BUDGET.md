# Pre-browser compute budget (M7)

## Purpose

This is the mandatory workload gate before any browser-core, UI or deployment
work.  It measures accepted scientific paths, not placeholder calculations.
The machine-readable run is
`reference/expected_outputs/m7_compute_budget.json` and is produced by
`scripts/benchmark_m7_compute_budget.py`.

## Reference-machine result

Run environment: Linux 7.0.0-27, CPython 3.14.4, accepted 129 by 131 M6 grid.
The endpoint is the certified `PF4_pair` negative radius-0.02 perturbation.

| Work | Wall time | Memory observation | Interaction implication |
|---|---:|---:|---|
| analytic forward baseline | 12.47 s | process reached 244 MiB | initialization/offline only |
| preview preparation | 0.091 s | already allocated | amortize once per anchor |
| one frozen-source preview | 0.071 s | no new peak | viable for local Web Worker feedback |
| exact current invariant | 4.31 s | already allocated | exact initialization only |
| exact free-boundary anchor | 8.05 s | process peak 344 MiB | not slider-synchronous work |
| one exact nonzero endpoint continuation | 106.51 s | process peak 344 MiB | asynchronous scientific job only |

The endpoint took eight accepted continuation substeps.  The benchmark does not
include the separately validated third-party reader/writer work; a full exact
GEQDSK production replay therefore has additional time after the nonlinear
continuation.

These are native Python reference results.  They are not an optimistic browser
estimate: WebAssembly/JavaScript and mobile devices may have lower available
memory and slower numerical loops.  The peak RSS is process-wide, so it is a
ceiling observation rather than a per-stage allocation measurement; it is still
far above a prudent interactive web-worker budget.

## Recommendation

Use a **hybrid deployment**:

1. static OpenFusionLab site and frozen datasets on Cloudflare Pages (or
   equivalent);
2. frozen-source preview, plotting, local import/export and lightweight geometry
   in a browser Web Worker;
3. an authenticated server-side scientific job service for exact M6/M7 nonlinear
   equilibria and exact GEQDSK exports, with explicit queued/running/success/
   failure state and no fallback to preview;
4. browser display compares preview with returned exact output and labels their
   different physical truth status.

Do **not** put the current Python exact solver in a Cloudflare Worker or promise
real-time exact slider updates.  Pure static/no-server is appropriate only for a
preview-only educational mode, which cannot claim re-equilibrated LCFS or exact
GEQDSK.

## Required owner decision

Before M8 starts, the owner must choose one of:

- hybrid (recommended);
- server-side exact only plus static presentation; or
- preview-only static first release, explicitly without exact response/export.

This decision changes deployment and UX sequencing, but not the frozen physics
or transport-neutral M7 response contract.
