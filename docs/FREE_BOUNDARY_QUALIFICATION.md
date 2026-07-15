# M6 free-boundary qualification record

## Scope and frozen starting point

M6 qualifies the local prescribed-PF-current response of
`solovev_free_boundary_fixed_ip_paxis`.  It does not alter the M5 cold-start
anchor, physical closure, COCOS 3 convention, signed-current convention, or the
Stage-2.5 GEQDSK file.  The canonical cold-start anchor remains
`e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83` on the
frozen 129 by 131 non-square mesh.

The candidate domain is the radius-0.02 ellipsoid in the accepted M4
per-current-group coordinates.  It is enforced before every solve and at every
continuation step; no value is clipped.  It remains a candidate until every
predeclared mesh/box/physical/export gate is satisfied.

## Evidence obtained so far

`reference/expected_outputs/free_boundary_m6_qualification_initial_fail.json`
preserves the first complete qualification run.  The corrected default-
environment rerun is
`reference/expected_outputs/free_boundary_m6_qualification.json` (SHA-256
`5f01de1d8aa070b78d95680e82dd88100727d0aa9e4824def45e3c41ac0494b3`).  It
binds the canonical cold-start ID
`e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83` and
records all 18 axis/coupled endpoint paths, the worst-direction
refined/repeat/return/waypoint/cross checks, failure mutations, parameter scans,
and supplied-case attempts.

- All 18 canonical endpoint paths passed, as did all five deterministic path
  checks for the worst endpoint.
- Outside-domain, non-finite-current, and negative-`F^2` requests failed with
  stable failure states and no equilibrium arrays.
- The high-elongation supplied case passed its exact-anchor bridge.  The supplied
  up/down-asymmetric and non-unit-triangularity cases did not pass the canonical
  symmetric-branch bridge; they are reported as unsupported validation cases,
  not silently selected as physical solutions.
- FreeGS 0.8.2 was executed in its isolated Python 3.12/NumPy 1.26 environment
  against the canonical anchor and a nonzero endpoint.  Its independent Green,
  topology and common-core comparisons passed their predeclared external gates.

## Open numerical finding — blocking exact-export qualification

The original box scans used non-nested grids, so linear interpolation phase
error contaminated their field comparison.  The scan runner now uses two
larger boxes that preserve production `dR` and `dZ` and include every production
node exactly.  Their field differences are `2.3084e-5` and `3.3238e-5`, both
well below the frozen `2e-3` gate.  The initial failure evidence is retained
rather than overwritten.

A distinct high-resolution finding remains.  The original 193 by 196 comparison
used piecewise-linear transfer between non-nested grids and reported
`3.2556489856426446e-3`.  An independent replay found that this was transfer
error: the solver represents flux with a bicubic `(Z,R)` spline, for which the
same gauge-aligned common-core difference is `9.838318784995044e-4`, below the
unchanged `2.0e-3` gate.  The M6 runner now uses this explicit bicubic transfer,
backed by an asymmetric non-square manufactured-field test; the old report is
retained as superseded evidence.  A separately reproduced 161 by 163 solve
converges in 76 iterations and has a bicubic common-core difference of
`5.644362896315806e-4`.  Geometry and source coefficients pass their stricter
comparisons.  A 257 by 261 solve has not met
the immutable `1e-8` nonlinear residual gate in 700 iterations; its minimum was
`1.44610465e-8` and final update `4.44315833e-8`.  Increasing damping can change
the tracked topology, and increasing ray/cut-cell resolution alone has not
removed the plateau.

This is an explicit **unsupported-resolution limitation**.  The threshold has
not been widened and no physical convention has changed.  The local M6 domain
may only be qualified for its frozen 129 by 131 production configuration after
the corrected 161 by 163/193 by 196, GEQDSK, external-reader and review gates
pass.  No API, file, browser golden or public claim may request or imply support
for the 257 by 261 configuration until a separate numerical-stability task
closes this finding.

## Current implementation repair

When a full fixed-point validation candidate crosses a transient cut-cell or
boundary-cache gate, the nonlinear solver now resumes from the prior state plus
the declared maximum damping times the residual.  It no longer seeds a two-state
cycle from a rejected full map.  Cold M5 anchor reproduction remains unchanged;
a mesh warm start is deliberately assigned its own content ID because the
floating-point state is different.

## Corrected local-domain result

After the bicubic transfer correction, the canonical M6 report at
`reference/expected_outputs/free_boundary_m6_qualification.json` is `passed`.
It records all 18 endpoint paths, all five worst-path checks, stable failure
mutations, the high-elongation case, 97/129/161/193 grid evidence, both nested
boxes and both parameter scans.  Required field/span comparisons are:

| Scan | field/span |
|---|---:|
| 97 by 99 coarse diagnostic | `1.7197602626196128e-3` |
| 161 by 163 | `5.644362896315806e-4` |
| 193 by 196 | `9.838318784995044e-4` |
| nested 145 by 147 box | `2.3084364183567022e-5` |
| nested 161 by 163 box | `3.3238066025766644e-5` |

The 257 by 261 stress configuration remains explicitly
`diagnostic_out_of_scope` and `nonlinear_not_converged`; no certificate, gfile,
browser golden or UI option claims that resolution.  The successful local-only
certificate is
`reference/expected_outputs/supported_current_domain.json`, with
`exact_geqdsk_qualified=false` and `production_ready=false` pending the final
export review gate.

Focused regression command:

```text
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python -m pytest -q \
  tests/free_boundary/test_exact_anchor.py tests/free_boundary/test_supported_domain.py
```

Result after the repair: `14 passed`.

## Next evidence required

1. Finish a converged nested-grid sequence and show the fixed production state
   meets the predeclared field threshold without relabelling the M5 anchor.
2. Rerun the complete M6 matrix in the default numerical environment so the
   canonical cold-anchor content ID is reproducible.
3. Generate the machine-readable domain certificate only if every gate passes.
4. Run exact-state GEQDSK SI/profile/CURRENT/Q/COCOS/PSIRZ and third-party
   validation only for a genuinely qualified state.
5. Conduct detached adversarial review, repair any findings, and record a
   truthful acceptance decision.
