# OFL-WF-001 — adversarial review

## Review identity

- Reviewer/context: Codex, explicit second-pass reviewer role.
- Mode: `role_separated`.
- Base ref: `9737a05b8d4d2defe0722f25dca89c180b19d96e`.
- Reviewed ref: `684fe18388c9e3a12b8e9a56a13de9f8ce91d641`.
- Review is read-only: yes; no repository file was edited until attacks and
  findings were complete.
- Known independence limitation: same session/context. This is allowed only
  because the task is medium risk; high/critical work is machine-blocked unless
  it records `fresh_context` or `detached` review.

## Claim reconstructed from specification

The change must preserve the completed scientific baseline while introducing a
repository-native, non-bypassable evidence loop. It must distinguish future
physics products, require independent scientific checks and design evidence,
prevent unresolved blocking findings from acceptance, and not start any future
solver or browser milestone.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Scope escape | Compare `9737a05..684fe18` paths and search future-scope language | Only workflow/docs/tests/skill changed; no `solver/`, output, or reference result | pass |
| Patch hygiene | `git diff --check 9737a05 684fe18` | exit zero | pass |
| Skill structure | official skill-creator `quick_validate.py` | `Skill is valid!` | pass |
| Missing task evidence | Remove scope/capabilities/artifacts in negative tests | targeted tests reject them | pass |
| Physics independence bypass | Give a physics task one validation path | spec gate rejects it | pass |
| UI evidence bypass | Give a UI task empty design/accessibility data | spec gate rejects it | pass |
| Same-context high-risk review | Set risk high with `role_separated` | review gate rejects it | pass |
| Open major finding | Mark major finding `open` | fix and acceptance gates reject it | pass |
| Fake Git evidence | Use `1234567`; `git cat-file -e '1234567^{commit}'` fails | positive test still passed all gates | finding F-001 |
| Mismatched review target | Set `review.reviewed_ref=deadbeef` | `validate_manifest(..., 'review')` returned `[]` | finding F-001 |
| Partial workflow false success | Run/status-inspect an implemented but unaccepted manifest | `status` returns zero when any early gate passes | finding F-002 |
| Hidden accepted limitation | Add a minor `accepted_limitation`, keep decision `pass` and limitations empty | acceptance validation returned `[]` | finding F-003 |

## Findings

### OFL-WF-001-F001 — major — Git evidence is not tied to repository commits

- Status: open.
- Evidence: `1234567` satisfies the regex and the positive fixture passes every
  gate, while Git reports it is not an object. `reviewed_ref=deadbeef` also passes
  because only non-empty text is required.
- Violated requirement and impact: machine-verifiable evidence can claim review
  or acceptance of code that does not exist or was not the implemented code.
- Required correction: resolve refs as Git commit objects in the selected
  repository; require implementation to descend from the frozen base, reviewed
  ref to equal the implementation commit, fix to descend from implementation,
  and accepted ref to descend from the fix.
- Required regression: temporary real Git repository with valid ancestry plus
  fake, divergent, mismatched, and non-commit ref cases.

### OFL-WF-001-F002 — major — `status` returns success for a partial workflow

- Status: open.
- Evidence: `_command_status` returns zero when `any(summary.values())`; a
  specified or implemented task therefore has a successful process exit despite
  `acceptance=false`.
- Violated requirement and impact: automation can mistake an intermediate task
  for an accepted milestone.
- Required correction: return success only when the acceptance gate passes while
  continuing to print all gate states.
- Required regression: CLI test for an intermediate manifest returning nonzero
  and an accepted manifest returning zero.

### OFL-WF-001-F003 — major — accepted limitations can be omitted from acceptance

- Status: open.
- Evidence: a minor finding with `status=accepted_limitation` passes with
  `decision=pass` and an empty limitations list.
- Violated requirement and impact: handoff/release claims can silently lose known
  limitations, defeating evidence traceability.
- Required correction: add structured accepted-finding IDs, require exact
  agreement with review findings, and force `pass_with_limitations` plus a
  non-empty human-readable limitation when any is accepted.
- Required regression: hidden, missing-ID, extra-ID, and fully disclosed cases.

### OFL-WF-001-F004 — minor — bootstrap review is not context-independent

- Status: accepted_limitation.
- Evidence: the current execution policy did not authorize subagent delegation,
  so the same Codex context performed a separate read-only pass.
- Impact: possible shared blind spots for this process-only bootstrap.
- Required action: disclose in acceptance. The implemented gate already forbids
  this mode for future high/critical tasks; M2 must use fresh/detached review.

## Scope and baseline audit

- Next milestone was not started: confirmed by the complete changed-path list.
- Frozen conventions/artifacts remain unchanged: no solver, expected output,
  canonical g-file, physics, normalization, COCOS, or GEQDSK file changed.
- Dependency/provenance review: no runtime/test dependency added. Official web
  sources and built-in skill/plugin availability are named; Opendesign is
  explicitly unverified rather than claimed.

## Review verdict

FAIL pending F-001, F-002, and F-003. F-004 is a disclosed non-blocking
limitation appropriate only to this medium-risk bootstrap. Re-review must execute
the original bypass attempts after fixes.
