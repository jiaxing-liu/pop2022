# OFL-PLAN-001 — fix and re-review

## Fix commit

`b9643a41eab39ce509c7a0118a940f3e5e596da6`

## Disposition

| Finding | Fix | Regression | State |
|---|---|---|---|
| F-001 | M4 is frozen-source/non-equilibrium preview only unless M3 proves otherwise; exact derivatives occur after M5 and compare in M6 | `test_preview_and_exact_response_are_not_conflated` | resolved |
| F-002 | Ignore `.dev.vars`, variants, and `.wrangler/`; document future secret-path rule | five-path `git check-ignore` test | resolved |
| F-003 | Disclose same-context plan review; retain detached/fresh requirement for M2 | manifest/acceptance limitation | accepted limitation |

## Re-review

- The initial response test failed because a literal assertion did not tolerate
  Markdown line wrapping. It was corrected to a whitespace-aware regex; this was
  a test defect, not a relaxation of the physics distinction.
- `model=frozen_source_preview`, `is_equilibrium=false`, and
  `model=re_equilibrated` now appear as non-overlapping contracts.
- M6 explicitly compares preview and exact-response behavior and validity range.
- `.env`, `.env.local`, `.dev.vars`, `.dev.vars.preview`, and `.wrangler/state`
  all resolve to tested ignore rules.
- `17 passed in 0.74s`; `git diff --check` passes.

No scientific or Cloudflare state changed. No secret was read.
