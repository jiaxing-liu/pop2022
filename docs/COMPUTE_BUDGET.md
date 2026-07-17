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
| analytic forward baseline | 12.517 s | process reached 245.1 MiB | initialization/offline only |
| exact current invariant | 4.421 s | no new peak | exact initialization only |
| exact free-boundary anchor | 8.630 s | process peak 345.5 MiB | not slider-synchronous work |
| content-bound exact preview anchor | 0.0037 s | no new peak | identity/validation cost |
| exact-state preview preparation | 0.144 s | no new peak | amortize once per anchor |
| one exact-state frozen-source preview | 0.097 s | no new peak | viable as a server preview request |
| one exact nonzero endpoint continuation | 110.408 s | process peak 345.5 MiB | asynchronous scientific job only |
| exact endpoint GEQDSK build | 5.714 s | no new peak | asynchronous export stage |
| evidence-bound GEQDSK write | 0.031 s | no new peak | atomic file/metadata output |

The subsequently frozen four-endpoint `h`/`h/2` local-response runs took
1181.80 s for `PF1_pair`, 1004.96 s for `PF2_pair`, and 976.67 s for
`PF4_pair`.  These are qualification/offline derivative products, not the cost
of one ordinary exact solve.

The endpoint took eight accepted continuation substeps.  The benchmark now
includes the complete production GEQDSK physics build and evidence-bound project
writer.  Its output is production-ready, q validation is
`success_with_warnings` under the frozen X-point limitation, and the temporary
gfile SHA-256 is
`170b07e529b049914503b80b3b85fe3053653346dcf8ae7ae03b285b3ca52297`.
Third-party readers are not reinstalled or timed in every workload run; their
accepted M6 two-reader certificate is validated by the writer before output.

Recorded dependency versions are NumPy 2.5.1, SciPy 1.18.0, SymPy 1.14.0,
Matplotlib 3.11.0, FreeQDSK 0.5.2 and eqdsk 0.8.0.  The machine-readable budget
SHA-256 is
`10555722e37857b9d97f4dc018504bbad7806b7127e06a2251817a82d12d4d12`.

These are native Python reference results.  They are not an optimistic browser
estimate: WebAssembly/JavaScript and mobile devices may have lower available
memory and slower numerical loops.  The peak RSS is process-wide, so it is a
ceiling observation rather than a per-stage allocation measurement; it is still
far above a prudent interactive web-worker budget.

## Recommendation

Use a **thin-client / single-kernel deployment**:

1. static OpenFusionLab site and frozen datasets on Cloudflare Pages (or
   equivalent);
2. the Python scientific service provides both cached frozen-source preview and
   exact computations; the browser performs only plotting and presentation;
3. an authenticated server-side scientific job service for exact M6/M7 nonlinear
   equilibria and exact GEQDSK exports, with explicit queued/running/success/
   failure state and no fallback to preview;
4. browser display compares preview with returned exact output and labels their
   different physical truth status.

Do **not** put the current Python exact solver in a Cloudflare Worker or promise
real-time exact slider updates.  Pure static/no-server is appropriate only for a
preview-only educational mode, which cannot claim re-equilibrated LCFS or exact
GEQDSK.

## Owner deployment decision

On 2026-07-16 the owner selected a single-kernel, server-compute architecture:

- the Python scientific kernel remains the only implementation of preview,
  exact equilibrium and GEQDSK physics;
- Cloudflare provides Pages, DNS/HTTPS and an outbound Tunnel;
- the current campus desktop runs a containerized API, one-concurrent-job exact
  worker and local persistent metadata/artifact storage;
- the browser is a thin visualization/API client and does not reimplement the
  scientific kernel in TypeScript or WebAssembly for the first release.

This satisfies the pre-browser workload gate.  The successor architecture task
must update the old portable-core milestones before web product code begins;
the decision does not change frozen physics or the transport-neutral M7
response contract.

## Target-design artifact update (2026-07-17)

The target-shape forward path remains asynchronous in the same single Python
worker. A normal target forward is ordinarily about 10–15 seconds on this host.
Adding the generic Stage-2.5 GEQDSK build performs the rectangular physical flux
grid, profiles, CURRENT, QPSI, round-trip and independent fixed-width checks.
The four tracked presets completed that opted-in path in 199.95 seconds total;
the separately measured asymmetric case completed in 51.90 seconds including
FreeQDSK 0.5.2 and eqdsk 0.8.0 reads. The UI therefore reports an additional
30–90 second range and leaves the option disabled by default. This does not
change the thin-client decision or add a browser scientific implementation.
