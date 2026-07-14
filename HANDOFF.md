# Current handoff

## Current milestone

Stage 1 source inventory is complete and the detailed language-specific analyses
are being written. Stages 2 and 2.5 have not started.

## Branch

`codex/solovev-stage-1-2-2.5`

## Last completed commit

`9753a33` (pre-task baseline; the first task commit is pending)

## Completed

- Repository/Git-root safety check and work branch creation.
- Full visual review of the supplied POP paper and GEQDSK-format PDF.
- Path-complete inventory, immutable SHA-256 manifest, and per-artifact numeric
  profiles for all 3618 paths / 808 unique contents.
- Visual audit of all unique PDF, EPS, and genuine PNG evidence.
- Full first-pass review of all unique Mathematica, MATLAB, and Fortran sources;
  all 18 primary Fortran source pairs pass syntax checking.
- Reconstructed four saved matching systems and verified saved currents against
  the actual RHS at `3e-15` to `4e-14` maximum absolute residual.
- Durable project rules, ordered plan, discrepancy register, and work log.

## Tests

No new solver tests exist yet. The inventory/profile scripts completed, all PDF
pages rendered successfully, and all 18 unique Fortran pairs passed syntax-only
compilation. Exact commands and findings are recorded in `docs/WORK_LOG.md`.

## Reproduced cases

None yet.

## Numerical differences

Legacy matching matrices are full rank but ill-conditioned: approximately
`4.48e8` to `2.68e10` in 2-norm. Saved-current residuals remain at floating-point
roundoff when the RHS is reconstructed correctly.

## GEQDSK status

Specification reviewed; implementation not started.

## QPSI status

Not started. It must not be fabricated or labelled production-ready before
independent validation.

## Known issues

- The parent workspace has an empty `.git/`, while the actual repository is the
  `pop2022/` child directory.
- Original POP sources are untracked in the baseline repository; they are being
  treated as immutable external reference material.
- A stale triangularity MATLAB grid copy uses `2 Z^2` where the paper, active
  notebook, primary MATLAB script, and Fortran all use `2 Z^4`.
- The asymmetric example's two stationary X points are at unequal flux; the lower
  X point defines the stored LCFS.
- Reply-era magnetic-field post-processing has a likely extra `2*pi`; it remains
  under normalization derivation and is not being silently adopted.

## Decisions needed

None at this checkpoint; see `docs/DECISIONS_NEEDED.md`.

## Files changed

- `AGENTS.md`
- `CLAUDE.md`
- `HANDOFF.md`
- `docs/PROJECT_RULES.md`
- `docs/REIMPLEMENTATION_PLAN.md`
- `docs/WORK_LOG.md`
- `docs/DISCREPANCIES.md`
- `docs/DECISIONS_NEEDED.md`
- `docs/SOURCE_INVENTORY.md`
- `scripts/inventory_sources.py`
- `scripts/profile_source_artifacts.py`
- `reference/source_manifest.csv`
- `reference/source_artifact_profiles.csv`
- `reference/original_checksums.sha256`

## Do not change

- Original reference code and data.
- Any normalization, flux sign, current direction, or `2*pi` convention after it
  is marked frozen in the physics/validation documents.
- Frozen reference outputs after regression acceptance.

## Next recommended action

Finish the Stage 1 Mathematica, MATLAB, Fortran, physics, numerical-method, I/O,
and validation documents; then freeze the symbolic and independent NumPy
interfaces before implementing Stage 2.
