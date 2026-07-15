# M6 FreeGS independent-equilibrium comparison

## Purpose and isolation

FreeGS is used only as an independently maintained validation implementation.
It is not imported by the OpenFusionLab solver, browser contract or runtime
GEQDSK path.  The main project environment uses Python 3.14/NumPy 2, whereas
FreeGS 0.8.2's critical-point code requires Python 3.12/NumPy 1.26; the
comparison therefore runs in the project-local isolated environment
`/home/cloud/software/openfusionlab/equilibrium/.venv-freegs312`.

Pinned execution:

```text
MPLCONFIGDIR=/tmp/openfusionlab-mpl312 OPENBLAS_NUM_THREADS=1 \
  /home/cloud/software/openfusionlab/equilibrium/.venv-freegs312/bin/python \
  -m pytest -q tests/free_boundary/test_freegs_comparison.py -m external_freegs
```

On 2026-07-15 it returned `2 passed, 7 warnings in 354.98s`.  The warnings are
FreeGS deprecations, not numerical failures; their package/Python/NumPy
compatibility is isolated and documented above.

## Compared closure

The adapter in `solver/free_boundary/freegs_comparison.py` expresses the exact
M5/M6 fixed-signed-`Ip`, fixed-axis-pressure, constant-Solov'ev profile in
FreeGS hooks.  It supplies the same coils, signs, free-space box, axis/X branch
seeds and physical normalization.  FreeGS independently performs its Green
boundary, Grad-Shafranov elliptic solve and critical-point/separatrix work.

The comparison intentionally does not copy a FreeGS reader or solver into this
repository.  The adapter tracks a named physical branch and rejects equally
plausible or topology-inconsistent candidates.

## Executed cases and gates

| State | Required check | Result |
|---|---|---|
| Canonical M6 cold anchor | common-core gauge-aligned field, axis/X, LCFS distance/area, signed current, `a`, `b`, unit Green check | pass |
| Nonzero certified endpoint | same checks after a `+0.02` PF1-group-radius current perturbation | pass |

The FreeGS grid is 257 by 257 and is adapter-normalized to OpenFusionLab's
internal `(Z,R)` order.  The tests require the final FreeGS fixed-point relative
map to be at most `5e-8`, unit-Green maximum error at most `5e-15`, no more
than four rejected separatrix points, and retained separatrix relative-flux
error at most `1e-3`.  The independent field/geometry gates are frozen in
`FreeGSComparison` and all pass.

## Interpretation and limitations

The comparison finds no sign, topology or extra-`2π` conflict.  It confirms the
COCOS-3 positive-span branch locally; it is not a claim that FreeGS has the
same discretization, contour representation or arbitrary-profile closure.
The project supports only the canonical symmetric branch/current domain.  The
up/down-asymmetric and nonunit-triangularity paper cases remain explicitly
unsupported M6 validation anchors rather than being selected by visual
similarity or contour order.
