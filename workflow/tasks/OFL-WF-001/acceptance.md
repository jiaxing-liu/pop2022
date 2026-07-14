# OFL-WF-001 — acceptance

## Decision

PASS_WITH_LIMITATIONS

The workflow is accepted for repository use. The sole limitation is that this
medium-risk bootstrap was reviewed in a separate read-only role within the same
Codex context. The gate requires a fresh or detached context for every future
high/critical task, including the next scientific qualification.

## Accepted state

- Branch: `codex/delivery-workflow-roadmap`.
- Acceptance-tested content ref:
  `614493b2f93043b33b119cebae6effc0a72ade84`.
- Frozen scientific/GEQDSK base:
  `9737a05b8d4d2defe0722f25dca89c180b19d96e`.
- Baseline tags: `stage-2.5-review-candidate` and
  `stage-2.5-external-validation-pass`.
- Canonical g-file SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md` and manifest | pass |
| Implementation | `684fe18388c9e3a12b8e9a56a13de9f8ce91d641` | pass |
| Adversarial review | `adversarial-review.md` | initially failed with 3 major findings |
| Fix/re-review | `54d1907258a7539eb35a0b9616003a3cd11249f4` and `fix-report.md` | pass; all majors resolved |
| Workflow tests | `python -m pytest tests/workflow -q` | 13 passed |
| Full repository | `python -m pytest -q` | 224 passed in 53.47s |
| Skill validation | official `quick_validate.py` | `Skill is valid!` |
| Original-source checksums | `sha256sum -c --quiet ...` | pass |
| Frozen g-file | `sha256sum output/symmetric_baseline/gfile` | unchanged |

## Completed

- Fast-forwarded the accepted GEQDSK/COCOS validation branch into `main` and
  added the local reviewed-baseline tag.
- Added the `openfusionlab-delivery` repository skill and five-stage task
  evidence model.
- Added deterministic gates for scope/evidence, independent science validation,
  UI design evidence, reviewer independence, Git ancestry, findings, fixes, and
  limitations.
- Added a roadmap that distinguishes frozen-source response, constrained
  re-equilibration, and a true free-boundary equilibrium.
- Added physics/software/UI adversarial attack packs, Figma-first design policy,
  WCAG/visual validation policy, and skill/plugin provenance rules.
- Performed a real read-only review, reproduced three false-success paths, fixed
  them, added regressions, and re-reviewed them.

## Explicitly not completed

- Independent M2 scientific qualification.
- Any PF-current response, inverse LCFS, or free-boundary solver.
- Any portable TypeScript/WebAssembly/Pyodide numerical core.
- Any Figma file, web UI, frontend, backend, server, or deployment.
- Any Opendesign installation or use claim.

## Findings and limitations

- Open critical: 0.
- Open major: 0.
- Resolved: F-001 Git evidence binding, F-002 partial-status false success, F-003
  hidden limitation.
- Accepted finding IDs: `OFL-WF-001-F004`.
- Accepted limitation: same-context role-separated review for this medium-risk
  bootstrap only.

## Reproduction

```bash
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python \
  scripts/workflow_gate.py status workflow/tasks/OFL-WF-001/manifest.json
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python \
  -m pytest tests/workflow -q
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
  /home/cloud/software/openfusionlab/equilibrium/.venv/bin/python -m pytest -q
sha256sum -c --quiet reference/original_checksums.sha256
sha256sum output/symmetric_baseline/gfile
```

## Handoff and stop

Fast-forward the accepted workflow branch into `main`, tag the final workflow
commit, and stop. M2 is the next recommended milestone but has not started.
