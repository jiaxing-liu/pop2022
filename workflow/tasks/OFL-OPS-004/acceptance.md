# OFL-OPS-004 — acceptance

## Decision

PASS

## Accepted state

- Branch: `codex/manual-deployment-runbook`.
- Accepted ref: `cd99bcd1f8bd2535fe9e2b8795aeaee31dc42489`.
- Implementation ref: `b21a1a352e32757a51b9e6ca59e9ac06c13355f9`.
- Fix ref: `c909fbed722b5d0d77ec2eff150f7887cb46dcdf`.
- Baseline: accepted `main` at
  `2876ce70eebf8d6e2c0abe52656dfcc7fb65132c`.
- Live deployment: unchanged by this documentation-only task.

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md`; machine spec gate | pass |
| Implementation | `implementation-report.md`; runbook, links and focused regression | pass |
| Adversarial review | `adversarial-review.md`; seven attacks | pass with two Minor repairs required |
| Fix/re-review | `fix-report.md`; copy/paste regressions | pass; both findings resolved |
| Final tests | 39 workflow, 53 Cloudflare, checksums, gfile and architecture | pass |

## Completed

- Added one discoverable operator source for current topology, state paths and
  responsibility boundaries.
- Added separate frontend Direct Upload and service/Kernel release lanes with
  preview, production qualification and correct rollback semantics.
- Added schema-aware backup/restore stop conditions and explicit destructive
  operation, immutable identity and secret-handling prohibitions.
- Added deterministic documentation regressions and linked the runbook from
  README, Cloudflare history and HANDOFF.
- Repaired every adversarial finding and preserved all original/scientific and
  live deployment state.

## Explicitly not completed

- No Pages, DNS, Tunnel, Docker, database, backup, secret or live service write.
- No M15 capacity/off-host backup qualification.
- No reverse LCFS, registration, browser Kernel, TypeScript/WASM solver, UI
  redesign or scientific change.

## Findings and limitations

- Open Critical: 0.
- Open Major: 0.
- Open Minor: 0.
- Accepted finding IDs: none.
- Task limitations: none. Dated runtime identities are intentionally labelled
  as snapshots and are not a substitute for future inventory.

## Reproduction

```bash
PY=/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python
"$PY" -m pytest tests/workflow/test_manual_deployment_runbook.py -q
"$PY" -m pytest tests/workflow -q
"$PY" -m pytest tests/deployment/test_cloudflare_release.py -q
"$PY" scripts/check_single_kernel_architecture.py
sha256sum -c --quiet reference/original_checksums.sha256
sha256sum output/symmetric_baseline/gfile
python3 scripts/workflow_gate.py validate \
  workflow/tasks/OFL-OPS-004/manifest.json --gate acceptance
```

## Handoff and stop

The next operator should start with
[`docs/MANUAL_DEPLOYMENT_UPDATE.md`](../../../docs/MANUAL_DEPLOYMENT_UPDATE.md),
then use the architecture/recovery references linked there. Snapshot identities
must be re-inventoried before a release. M15 remains the next product milestone
and has not started in this task.
