# M5 free-boundary validation

## Accepted M5 status

The implementation, first detached review, all nine finding regressions,
predeclared numerical matrix, focused detached re-review and acceptance pass.
M5 is frozen at `d27e92a242374ef4b9aceed014990586dc6f9de1`.

## Exact anchor

| Diagnostic | Value | Gate |
|---|---:|---:|
| nonlinear update | `6.8554718956e-9` | `1e-8` |
| discrete PDE residual | `9.3139686763e-10` | `1e-8` |
| independent Carlson Green boundary | `1.5327286953e-9` | `1e-8` |
| cache/direct difference | `4.7739719687e-16` | `1e-10` |
| actual nodal-PDE signed-current relative error | `9.34e-16` | `1e-8` |
| independent boundary-moment current relative error | `5.1045901659e-9` | `1e-8` |
| axis-pressure relative error | `0` | `1e-8` |
| LCFS relative flux error | `2.4392863404e-11` | `1e-6` |
| support relative area mismatch | `8.7964960445e-16` | `1e-3` |
| minimum box margin | `43.6810` cells | `4` cells |

The anchor has `a=1.1989600888479126`, `b=-0.9988421101720096` and preserves
`Ip_hat=-0.0013928392334833437`.

## Forward bridge

| Quantity | Value | Gate |
|---|---:|---:|
| axis displacement | `2.5951469e-5` | `2e-3` |
| limiting-X displacement | `2.5542681e-4` | `2e-3` |
| LCFS bidirectional distance | `3.1394189e-4` | `3e-3` |
| relative LCFS area difference | `3.0885536e-3` | `1e-2` |
| core field / forward span | `3.9494055e-3` | `1e-2` |
| relative `a` change | `8.6659263e-4` | `2e-2` |
| relative `b` change | `1.1578898e-3` | `2e-2` |

## Continuation matrix

The matrix uses 2% of the M4 internal per-group radii. It is branch-local test
evidence, not an operating region.

| Path | Accepted / rejected | Completed | Result |
|---|---:|---:|---|
| PF1 positive | `8 / 0` | `1.0` | pass |
| PF1 negative | `8 / 0` | `1.0` | pass |
| seven-group combined | `8 / 0` | `1.0` | pass |
| combined, capped at `1/16` | `16 / 0` | `1.0` | pass |
| positive then return, capped at `1/16` | `16 / 0` | `1.0` | pass |

Coarse/refined combined endpoints differ by `6.3551e-9` of anchor span,
`8.7831e-11` in axis position, and `1.5616e-10` in LCFS distance. Return-to-
anchor differences are `8.8286e-9` of span and `8.5761e-12` in axis position.
The full five-path run completed in `750.707 s` at implementation ref
`9889904484f76b15addac942eeecc09caefaf3e0`.

## Commands and evidence

```bash
python -m pytest tests/free_boundary -m 'not slow' -q
python -m pytest tests/free_boundary -q
python scripts/run_free_boundary_qualification.py
python -m solver.free_boundary.cli \
  --request reference/inputs/free_boundary_anchor.json \
  --output output/free_boundary_anchor
```

- `output/free_boundary_anchor/`: atomic JSON/CSV/NPZ/PNG anchor bundle;
- `reference/expected_outputs/free_boundary_m5_qualification.json`: all paths;
- `tests/free_boundary/`: analytic, numerical, truth, output and CLI regressions.

The complete M5 suite reports `36 passed in 165.76 s`; the complete repository
reports `325 passed in 262.08 s`. Focused repair tests live
in `test_adversarial_regressions.py` and reproduce every first-review attack.

## M5 limits

- Only the canonical symmetric anchor and deliberately small paths have been
  exercised. M6 must freeze a mesh/box/topology-qualified public domain.
- Independent FreeGS/TokaMaker execution has not yet run.
- M5 is dimensionless. Changed-current SI profiles, Q and GEQDSK are forbidden.
- Only the positive-span diverted constant-Solov'ev branch is implemented;
  arbitrary profiles, walls, limiter contact and time evolution are out of scope.
