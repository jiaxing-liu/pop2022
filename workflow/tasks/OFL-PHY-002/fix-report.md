# OFL-PHY-002 — fix and re-review report

## Fixed outcome

All six Major and one Minor detached-review findings are resolved. The revised
specification no longer treats the legacy grid current as continuum truth, no
longer assumes preview/exact first-order equivalence, and no longer assumes the
finite matching result is an exact free-boundary fixed point. It adds executable
anchor, supported-domain, physical-residual, normalization, and exact-GEQDSK
qualification rules.

## Finding resolution

| Finding | Correction | Regression/evidence | Status |
|---|---|---|---|
| F001 | exact `Ip` is frozen only after independent converged area/ray and Green-theorem moment paths; legacy value is provenance | continuum target/metadata test | resolved |
| F002 | separate second-order preview Taylor truncation from generally first-order exact model-form error | false first-order claim rejection test | resolved |
| F003 | add `forward_matched_anchor` → bridge-gated `free_boundary_anchor`; exact zero delta returns only the latter | anchor IDs/six bridge gates test | resolved |
| F004 | public exact domain is empty before M6; M5 is experimental; M6 must emit bounds/trust-region artifact | support policy/no-clipping test | resolved |
| F005 | add separate SI/CURRENT/profile/Q/COCOS/PSIRZ/boundary/two-third-party exact export gate | exact GEQDSK gate test | resolved |
| F006 | freeze scaled PDE and physical solved-boundary-minus-independent-Green residuals; cache is separate | residual formula/cache substitution test | resolved |
| F007 | state PF/plasma current scale and restrict v1 to the positive-span qualified branch | normalization/orientation test | resolved |

## Fix commit

`2c459b2b1657469956bcade93edf40fc379105b9`

## Focused detached re-review

- Worktree: `/tmp/openfusionlab-m3-rereview`, detached at the exact fix commit.
- Re-ran all 13 specification tests.
- Programmatically asserted one independent condition for each F001–F007.
- Checked the fix diff for whitespace/errors.
- Confirmed no solver, source, frozen result, or next-milestone code was changed.
- Result: every finding resolved; no new Critical/Major issue found.

## Regression results

| Command | Result |
|---|---|
| `python -m pytest tests/workflow/test_m3_physics_spec.py -q` | `13 passed in 0.03s` |
| detached F001–F007 assertion script | all seven booleans true |
| `git diff 8782474..2c459b2 --check` | passed |

## Remaining limitations

- M3 is still a specification, not a solver claim.
- The continuum anchor current intentionally remains `null` in the fixture until
  M5 executes and passes two convergent independent calculations.
- The public exact supported current domain is intentionally empty until M6.
- Exact GEQDSK export remains disabled until its full M6 gate passes.
