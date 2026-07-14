# Current handoff

## Current milestone

M1 delivery-workflow bootstrap is complete and accepted with one disclosed
review-independence limitation. Stage 1/2/2.5 plus external GEQDSK/COCOS remain
the frozen scientific foundation.

## Branch and accepted refs

- Current branch: `main`.
- Accepted delivery branch: `codex/delivery-workflow-roadmap`, fast-forwarded
  without conflict.
- Workflow acceptance commit and local tag:
  `2a62aa0bec71d38fbc9c29c4df74fe13d9906852`
  (`workflow-bootstrap-pass`).
- Acceptance-tested content ref:
  `614493b2f93043b33b119cebae6effc0a72ade84`.
- Workflow implementation: `684fe18388c9e3a12b8e9a56a13de9f8ce91d641`.
- Workflow fix: `54d1907258a7539eb35a0b9616003a3cd11249f4`.
- Frozen external-validation base:
  `9737a05b8d4d2defe0722f25dca89c180b19d96e`.
- Local tags: `stage-2.5-review-candidate`,
  `stage-2.5-external-validation-pass`, and `workflow-bootstrap-pass`.

## Completed

- Merged the accepted GEQDSK/COCOS validation into `main` without changing the
  baseline.
- Added `docs/ROADMAP.md` with M1-M8 dependencies through scientific
  qualification, response definition, reference solver, portable core, design
  system, browser explorer, and release qualification.
- Added `$openfusionlab-delivery`, task manifests, deterministic gates, five
  templates, and explicit milestone stop rules.
- Added adversarial physics, numerical, software/data, UI, accessibility, and
  aesthetic review protocols.
- Added Figma-first design-system planning and a provenance-aware skill/plugin
  policy. Opendesign remains unverified; no use is claimed.
- Dogfooded the process: review found 3 major issues, fixes added regressions, and
  re-review resolved all 3.

## Tests

```text
python -m pytest tests/workflow -q
13 passed in 0.72 s

MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
224 passed in 53.47 s

skill-creator quick_validate.py .agents/skills/openfusionlab-delivery
Skill is valid!

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

The canonical g-file hash remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
No `solver/`, expected-output, output, or input-case path changed in M1.

## Adversarial review

- F-001 major, resolved: evidence refs now resolve to real Git commits with exact
  review binding and base/implementation/fix/acceptance ancestry.
- F-002 major, resolved: `status` returns zero only after acceptance.
- F-003 major, resolved: accepted limitations require exact finding IDs and
  `pass_with_limitations` disclosure.
- F-004 minor, accepted limitation: this medium-risk bootstrap used a
  role-separated same-context review. High/critical tasks require fresh-context
  or detached review.

## Scientific and GEQDSK status

- Frozen forward solver and GEQDSK status remain `PASS_WITH_LIMITATIONS` only
  because exact-separatrix Q holds the last interior value.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PSIRZ order, and canonical
  g-file are unchanged.
- FreeQDSK 0.5.2 and eqdsk 0.8.0 validation evidence remains valid.

## Do not change

- Original POP reference code/data and frozen expected outputs.
- COCOS 3, psi/F/q/Ip/B0 signs, normalization, and single-`2*pi` convention
  without an explicitly accepted migration task.
- The Python scientific solver as the reference oracle for future ports.
- A task's review findings or acceptance evidence merely to make a gate pass.

## Next recommended milestone

M2: an independent, read-only scientific qualification of the frozen equilibrium
and exact-X-point Q boundary policy. It must use a fresh or detached review
context. Only after M2 may M3 freeze the physical meaning of a changed-PF-current
“new LCFS.”

M2 has not started. No inverse/free-boundary solver, Figma design, browser,
frontend/backend, TypeScript, WebAssembly, or deployment was implemented in M1.
