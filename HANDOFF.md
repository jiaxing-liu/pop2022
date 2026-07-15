# Current handoff

## Current milestone

M2 independent scientific qualification is complete after detached review,
Major-finding repair, and detached re-review. M3 PF-current response physics
specification is the active successor; continuous authorization carries through
M15 unless a true physical or external-account blocker is found.

## Branch and accepted refs

- M2 branch: `codex/scientific-qualification-m2`.
- M2 implementation: `f5708a4d67fb03b671c3106f2a55db3527ff086d`.
- Complete M2 fix:
  `f4a9f20defe61c0fa6b397d0caca21053287df37`.
- M2 detached re-review: pass with exact-X q limitation.
- Existing tags: `stage-2.5-review-candidate`,
  `stage-2.5-external-validation-pass`, and `workflow-bootstrap-pass`.

## Completed

- Stage 1/2/2.5 and two-reader external GEQDSK/COCOS validation remain frozen.
- Delivery workflow, evidence gates, and adversarial review protocol are active.
- M2 independently qualifies equations, four-case geometry, Green/current/PF
  response, all convergence scans, SI/COCOS/GEQDSK, and q.
- `docs/PROGRAM_EXECUTION_PLAN.md` maps tasks 1–45 through M3–M15.
- Cloudflare and secret handling are preview-first, reversible, and tested.
- Frozen-source preview and exact re-equilibrated response are distinct models.

## Tests

```text
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
254 passed in 58.98 s

python -m pytest tests/qualification/test_independent_science.py -q
26 passed in 4.64 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

Canonical g-file SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Adversarial review

- M2 F001 major, resolved: every critical report field controls the verdict.
- M2 F002 major, resolved: four-case geometry and exact PF target are audited.
- M2 F003 major, resolved: convergence and far-field Green attacks are present.
- M2 F004 major, resolved: report is relocated-worktree deterministic and all
  consumed sources/artifacts are hash-gated.
- M2 F005 minor, resolved: finite/Q-sign mutation evidence is accurate.

## Scientific and GEQDSK status

- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, R-fastest PSIRZ, and the
  single-`2*pi` convention are unchanged.
- Exact-separatrix Q is independently confirmed singular; the documented
  last-interior hold remains a GEQDSK representation limitation.
- FreeQDSK 0.5.2 and eqdsk 0.8.0 compatibility evidence remains valid.

## Do not change

- Original POP code/data, frozen expected outputs, and canonical g-file.
- Frozen COCOS/sign/normalization/`2*pi` conventions without an accepted
  migration task.
- The Python scientific solver as oracle for later portable implementations.
- Secret literals, workflow findings, or failed results merely to pass a gate.

## Next action

Accept and tag M2, fast-forward it to `main`, then create the M3 specification
branch. Freeze the preview/re-equilibrated equations, constraints, topology and
failure semantics before implementing any changed-current solver. Website and
deployment work remain sequenced after the scientific/browser milestones.
