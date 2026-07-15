# OFL-ARCH-001 — acceptance

## Decision

PASS

## Accepted state

- Branch: `codex/single-python-kernel-architecture`
- Acceptance-tested ref: `a71f000ac22a42dc21d49f49566a6afacf7a696f`
- Predecessor tag: `m7-qualified-response-accepted`
- New tag after final evidence commit: `single-python-kernel-architecture-accepted`
- Canonical gfile SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md`, commit `65576d7` | pass |
| Implementation | `implementation-report.md`, implementation `6ff1972` | pass |
| Adversarial review | `adversarial-review.md`, six Major findings | pass as review evidence; acceptance initially blocked |
| Fix/re-review | `fix-report.md`, fix `497b841`, detached focused replay | pass; all six resolved |
| Final tests | architecture checker, focused 16-test suite, full 359-test repository, source/gfile integrity | pass |

## Completed

- Accepted exactly one transport-independent Python scientific Kernel and
  retired all browser scientific reimplementation work.
- Accepted Pages plus outbound Tunnel and a no-public-port local API boundary.
- Accepted one preview API, one exact-worker supervisor and disposable job
  child, same-host SQLite WAL and immutable local artifacts.
- Accepted idempotent bounded admission, exact session/CORS/CSRF behavior,
  least-privilege containers, backup/restore/secret recovery and host migration.
- Mapped requested tasks 1–45 exactly once and froze the remaining M8–M15
  implementation/review/repair/acceptance sequence.

## Explicitly not completed

- No Kernel facade/schema/golden implementation (M8).
- No API, worker, SQLite schema, artifact code, Docker/Compose or Tunnel resource
  (M9/M14).
- No design system, website, Explorer, browser exports/history or deployment
  (M10–M15).
- No physical convention, supported-current-domain or scientific baseline
  change.

## Findings and limitations

- Open critical: 0
- Open major: 0
- Accepted finding IDs: none
- Accepted minor limitations: none inside this architecture milestone
- Later release blockers remain explicit: off-host backup target, implemented
  restore/secret drill, accepted service and deployment tests, and the existing
  exact-X Q/current-domain scientific limits.

## Reproduction

```bash
python scripts/check_single_kernel_architecture.py
python -m pytest tests/workflow/test_single_kernel_architecture.py \
  tests/workflow/test_workflow_gate.py -q
python -m pytest -q
sha256sum -c --quiet reference/original_checksums.sha256
sha256sum output/symmetric_baseline/gfile
python scripts/workflow_gate.py validate \
  workflow/tasks/OFL-ARCH-001/manifest.json --gate acceptance
```

Observed: architecture/workflow `16 passed in 0.78 s`; complete repository
`359 passed, 1 skipped in 580.14 s`.  The skip is the previously documented
FreeGS environment compatibility item.

## Handoff and stop

`HANDOFF.md`, README, roadmap and work log identify M8 as active next.  This task
stops at the architecture boundary; the M8 implementation is not included.
