# OFL-RSP-003 — implementation report

## Implemented outcome

M4 now provides a deterministic frozen-plasma PF-current field and topology
preview. It loads a content-addressed read-only forward anchor, evaluates exact
vacuum-group superposition on an `(NZ,NR)` grid, tracks/classifies the axis and
declared saddles, reconstructs the axis-connected separatrix proxy, reports shape
observables and trust diagnostics, and independently checks implicit response
derivatives against adaptive central differences. Every result is permanently
labelled `is_equilibrium=false` and GEQDSK export rejects it before reproduction.

## Traceability

| Requirement | Implementation | Executable evidence |
|---|---|---|
| Immutable qualified anchor | `solver/response/anchor.py` | checksum/tamper/read-only tests |
| Exact group-field superposition | `preview.py` response grid/evaluator | asymmetric direct-Green, sign, linearity tests |
| Critical/topology tracking | whole-grid scan, Hessian association, ray roots | classification/containment/X/flux/domain tests |
| Local linear response | implicit critical/crossing/shape derivatives | `h`/`h/2` central-difference oracle |
| Symmetric and asymmetric behavior | pair and 14-independent-coil cases | vertical-response regression |
| Trust and named failure states | flux/displacement radii and no-payload failures | outside-domain, conditioning, nonfinite, topology tests |
| Atomic reloadable output | `solver/response/output.py` | marker protection and stale-payload removal tests |
| Truth/export guard | immutable flags and GEQDSK model gate | explicit CLI rejection regression |

## Numerical evidence

- Direct group-response interpolation versus filament Green values at 12
  asymmetric held-out points: maximum error below `1e-9`.
- Baseline runtime diagnostic: `4.066580405748255e-12` maximum held-out error.
- Implicit versus adaptive finite-difference analytic response:
  maximum absolute difference `8.944766060281495e-06`; maximum tolerance-scaled
  difference `4.8661207469054664e-04` (pass requires at most one).
- Frozen-source zero delta reproduces the anchor arrays exactly; field
  decomposition maximum error is zero.
- The symmetric paired-coil axis-Z response is below `2e-8`; the independent
  asymmetric configuration has a nonzero response above `1e-2`.

## Commits

- Base/spec ref: `4d7f567`
- Implementation commit: `665b49e8d388a001bc11f40df51e0462c2f945c5`

## Tests and integrity

| Command | Result |
|---|---|
| `python -m pytest tests/response -q` | `16 passed in 38.96s` |
| `python -m py_compile solver/response/*.py solver/geqdsk/cli.py` | passed |
| `git diff 4d7f567..665b49e --check` | passed |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed |
| `sha256sum output/symmetric_baseline/gfile` | `878f3331...76c78b5`, unchanged |

## Files changed

- `solver/response/`: model, anchor, field/topology/response engine, output, CLI.
- `solver/geqdsk/cli.py`: reject non-equilibrium/forbidden model documents.
- `tests/response/`: anchor, field, geometry, derivatives, failure, output, CLI.

## Limitations

- This is a field/topology preview with frozen plasma current and support; it is
  not a new equilibrium and cannot emit GEQDSK.
- Its ellipsoidal trust metric is an internal Taylor/topology diagnostic, not a
  publicly qualified current domain.
- Exact free-boundary anchor construction, continuation, current-domain
  qualification, and exact-model export remain M5/M6 work.

## Detached review handoff

Review immutable commit `665b49e8d388a001bc11f40df51e0462c2f945c5`
against `task-spec.md`. Attack content identity, spline derivative order,
critical-root completeness/assignment, exact-X degeneracy, ray-root topology,
trust-radius units, failure truth semantics, atomic replacement, and any path
that could mislabel or export the preview as an equilibrium.
