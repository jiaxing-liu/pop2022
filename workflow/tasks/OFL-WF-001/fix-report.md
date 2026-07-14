# OFL-WF-001 — fix and re-review report

## Fix commit

- Commit: `54d1907258a7539eb35a0b9616003a3cd11249f4`.
- Reviewed implementation ref: `684fe18388c9e3a12b8e9a56a13de9f8ce91d641`.

## Finding disposition

| Finding | Change | Regression | Re-review evidence | Final state |
|---|---|---|---|---|
| F-001 | Resolve refs through Git; enforce base/implementation/fix/acceptance ancestry and exact reviewed implementation | real temporary Git history plus fake, mismatched, and divergent refs | original `1234567`/`deadbeef` bypass now rejected; two targeted tests pass | resolved |
| F-002 | `status` returns zero only when the acceptance gate passes | partial and accepted CLI manifests | partial returns 1 with `acceptance:false`; accepted returns 0 | resolved |
| F-003 | Add exact `accepted_finding_ids` agreement and require `pass_with_limitations`/text | hidden, fully disclosed, and extra-ID cases | undisclosed and extra IDs fail; exact disclosure passes | resolved |
| F-004 | No code change; retain medium-risk bootstrap disclosure | high-risk same-context rejection remains tested | gate rejects `role_separated` at high/critical risk | accepted limitation |

## Adjacent-path audit

All evidence refs—not only implementation—were checked for the same defect class.
Base refs must resolve to a commit; implementation must descend from base; review
must resolve to the implementation commit; fix must descend from implementation;
acceptance must descend from fix. Ref parsing uses argument arrays plus
`--end-of-options`, avoiding shell/ref-option injection.

Acceptance limitations were audited in both directions: every review finding
marked `accepted_limitation` must appear exactly once in the structured ID list,
and no unknown/duplicate ID may be added. `pass` must have no limitation text;
accepted findings force `pass_with_limitations`.

## Final tests

| Command | Result | Evidence |
|---|---|---|
| Four original bypass regressions | passed | `4 passed in 0.36s` |
| `python -m pytest tests/workflow -q` | passed | `13 passed in 0.72s` |
| official skill `quick_validate.py` | passed | `Skill is valid!` |
| `git diff --check` | passed | exit status zero |

The complete repository suite and immutable-source/hash checks are reserved for
final acceptance after all evidence files are complete.

## Remaining minor findings/limitations

- OFL-WF-001-F004: this bootstrap used a role-separated same-context review. It is
  recorded for acceptance; M2 and all high/critical tasks must use a fresh or
  detached review context.

## Re-review verdict

The three original false-success paths are no longer reproducible. The expanded
13-test suite passes, no critical/major finding remains open, and the fixes do not
touch the scientific baseline. Proceed to final full-suite acceptance.
