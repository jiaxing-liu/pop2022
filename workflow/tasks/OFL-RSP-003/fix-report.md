# OFL-RSP-003 — fix and focused re-review

## Fixed outcome

All five Major and three Minor findings from the detached M4 attack pass are
resolved. The preview now gates actual combined forcing and critical displacement,
uses converged finite-difference rows for area/perimeter, binds every anchor
artifact/configuration into its identity, adaptively gates Richardson convergence,
rejects a lower competing saddle, propagates conventions, prevents contradictory
output, and robustly publishes strict-input/named failures.

## Finding resolution

| Finding | Correction | Regression | Status |
|---|---|---|---|
| F001 | final trust is max of ellipsoidal, actual combined forcing, and combined critical displacement | seven-group `r/sqrt(N)` forcing attack | resolved |
| F002 | linear prediction uses analytic rows plus converged FD area/perimeter rows | nonzero hybrid area/perimeter prediction | resolved |
| F003 | hash binds LCFS, filaments, groups, critical seeds/index and all arrays | LCFS and filament tamper rejection | resolved |
| F004 | up to four step halvings; every Richardson row is gated and maximum published | normal pass plus deliberately over-tight failure | resolved |
| F005 | positive-span saddle below selected level raises `limiting_branch_changed` | adversarial lower-saddle injection | resolved |
| F006 | JSON repeats COCOS 3, psi/Bp/current/length/flux and no-extra-2pi rules | exact convention mapping assertion | resolved |
| F007 | writer rejects failed or identity-mismatched Jacobians | two contradiction regressions | resolved |
| F008 | strict `NaN` rejection and stable failure-prefix propagation | invalid-constant and domain-contact CLI tests | resolved |

## Fix commit

`11e645b0426dda4c4e29d24cb4960f12cfe4896f`

## Focused detached re-review

- Worktree: `/tmp/openfusionlab-m4-rereview-jeqSGd`.
- Ref: exact fix commit above, detached/read-only.
- Re-ran all M4 response tests: `22 passed in 38.51s`.
- Re-asserted one source condition and executable regression for F001–F008.
- `git diff 665b49e..11e645b --check` passed.
- Result: all findings resolved; no new Critical/Major finding.

## Complete verification

| Command | Result |
|---|---|
| `python -m pytest tests/response -q` | `22 passed in 38.50s` |
| `python -m pytest -q` | `289 passed in 97.06s` |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed |
| canonical gfile SHA-256 | `878f3331...76c78b5`, unchanged |

## Remaining model boundaries

- M4 remains a non-equilibrium frozen-source field/topology preview.
- Its internal trust region is not the M6 supported physical current domain.
- GEQDSK remains forbidden for this model.
- Exact free-boundary anchor and continuation remain M5; none was started here.
