# Current handoff

## Current milestone

The task 1–45 execution plan is accepted. M2 independent scientific
qualification is the active successor; continuous authorization carries through
M15 final release unless a true physical or external-account blocker is found.

## Branch and accepted refs

- Planning branch: `codex/program-execution-plan` (ready for fast-forward merge).
- Acceptance-tested content ref:
  `d9047213d267098441c75d650993b8d99597c8dc`.
- Planning implementation: `0f627042e485c2844de8339a0458cbd89db9b18f`.
- Planning fix: `b9643a41eab39ce509c7a0118a940f3e5e596da6`.
- Frozen foundation on `main`:
  `d239cb02b59a51b1fd5f71e38c6d3948a5dc7018`.
- Existing tags: `stage-2.5-review-candidate`,
  `stage-2.5-external-validation-pass`, and `workflow-bootstrap-pass`.

## Completed

- Stage 1/2/2.5 and two-reader external GEQDSK/COCOS validation remain frozen.
- Delivery workflow, evidence gates, and adversarial review protocol are active.
- `docs/PROGRAM_EXECUTION_PLAN.md` maps tasks 1–45 through M2–M15.
- Cloudflare and secret handling are preview-first, reversible, and tested.
- Frozen-source preview and exact re-equilibrated response are distinct models.

## Tests

```text
python -m pytest tests/workflow/test_program_plan.py tests/workflow/test_workflow_gate.py -q
17 passed in 0.74 s

MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
228 passed in 55.38 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

Canonical g-file SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Adversarial review

- F001 major, resolved: M4 is frozen-source preview only; exact equilibrium
  response follows nonlinear re-equilibration and is compared in M6.
- F002 major, resolved: `.dev.vars*` and `.wrangler/` are ignored and tested.
- F003 minor, accepted limitation: this medium-risk plan used same-context
  role-separated review. All high/critical milestones require detached/fresh
  review.

## Scientific and GEQDSK status

- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, R-fastest PSIRZ, and the
  single-`2*pi` convention are unchanged.
- Exact-separatrix Q remains a documented last-interior hold pending M2 audit.
- FreeQDSK 0.5.2 and eqdsk 0.8.0 compatibility evidence remains valid.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- Frozen COCOS/sign/normalization/`2*pi` conventions without an accepted
  migration task.
- The Python scientific solver as oracle for later portable implementations.
- Secret literals, workflow findings, or failed results merely to pass a gate.

## Next action

Fast-forward the accepted planning branch into `main`, tag it, then create the M2
scientific-qualification branch and begin a read-only raw-source re-derivation.
No inverse solver, website, or deployment work should precede M2 acceptance.
