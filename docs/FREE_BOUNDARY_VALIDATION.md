# M5 free-boundary validation

## Pre-review status

Implementation and the predeclared numerical matrix pass. This is not final M5
acceptance: critical-risk detached adversarial review and fix/re-review remain.

## Exact anchor

| Diagnostic | Value | Gate |
|---|---:|---:|
| nonlinear update | `5.8216874728e-9` | `1e-8` |
| discrete PDE residual | `9.5248263487e-9` | `1e-8` |
| independent Green boundary | `1.1795853326e-9` | `1e-8` |
| cache/direct difference | `4.7755277980e-16` | `1e-10` |
| signed-current relative error | `1.5568231371e-16` | `1e-8` |
| axis-pressure relative error | `0` | `1e-8` |
| LCFS relative flux error | `2.7332960994e-11` | `1e-6` |
| support relative area mismatch | `6.6025052915e-16` | `1e-3` |
| minimum box margin | `43.6741` cells | `4` cells |

The anchor has `a=1.1988778446679578`, `b=-0.998512815975015` and preserves
`Ip_hat=-0.0013928392334833437`.

## Forward bridge

| Quantity | Value | Gate |
|---|---:|---:|
| axis displacement | `9.6439332e-5` | `2e-3` |
| limiting-X displacement | `2.4207079e-4` | `2e-3` |
| LCFS bidirectional distance | `2.8833458e-4` | `3e-3` |
| relative LCFS area difference | `2.3151768e-3` | `1e-2` |
| core field / forward span | `8.8185160e-3` | `1e-2` |
| relative `a` change | `9.3512944e-4` | `2e-2` |
| relative `b` change | `1.4871840e-3` | `2e-2` |

## Continuation matrix

The matrix uses 2% of the M4 internal per-group radii. It is branch-local test
evidence, not an operating region.

| Path | Accepted / rejected | Completed | Result |
|---|---:|---:|---|
| PF1 positive | `8 / 0` | `1.0` | pass |
| PF1 negative | `8 / 0` | `1.0` | pass |
| seven-group combined | `8 / 0` | `1.0` | pass |
| combined, initial `1/16` | `9 / 0` | `1.0` | pass |
| positive then return | `9 / 0` | `1.0` | pass |

Coarse/refined combined endpoints differ by `9.7704e-9` of anchor span,
`1.7011e-11` in axis position, and `3.0632e-11` in LCFS distance. Return-to-
anchor differences are `7.6381e-9` of span and `4.4763e-11` in axis position.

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

## M5 limits

- Only the canonical symmetric anchor and deliberately small paths have been
  exercised. M6 must freeze a mesh/box/topology-qualified public domain.
- Independent FreeGS/TokaMaker execution has not yet run.
- M5 is dimensionless. Changed-current SI profiles, Q and GEQDSK are forbidden.
- Only the positive-span diverted constant-Solov'ev branch is implemented;
  arbitrary profiles, walls, limiter contact and time evolution are out of scope.

