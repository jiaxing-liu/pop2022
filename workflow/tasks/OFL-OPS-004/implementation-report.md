# OFL-OPS-004 — implementation report

## Implemented outcome

The repository now has one recurring operator runbook for the accepted
Cloudflare Pages Direct Upload plus campus-host container deployment. A new
maintainer can select a frontend-only, service/Kernel or schema-migration lane,
follow real repository commands, preserve the one-Python-Kernel boundary and
use explicit validation and rollback stop conditions without reading historical
milestone evidence first.

## Traceability

| Requirement/done condition | Artifact | Test/evidence |
|---|---|---|
| Architecture and responsibility map | `docs/MANUAL_DEPLOYMENT_UPDATE.md` sections 1–4 | required-marker regression |
| Frontend version/build/preview/production/rollback | runbook section 5 | CLI help replay plus branch-marker regression |
| Service/Kernel backup/build/replace/validate/rollback | runbook section 6 | service/deployment CLI help replay and path checks |
| Frozen boundaries and safe handoff | runbook sections 3, 7 and 8 | forbidden-command and secret scans |
| Discoverability | `README.md`, `docs/CLOUDFLARE_DEPLOYMENT.md`, `HANDOFF.md` | relative-link regression |
| Durable executable contract | `tests/workflow/test_manual_deployment_runbook.py` | 3 focused and 39 workflow tests passed |

## Commits

- Base ref: `2876ce70eebf8d6e2c0abe52656dfcc7fb65132c`.
- Specification commit: `40c3ac4`.
- Implementation commit: `b21a1a352e32757a51b9e6ca59e9ac06c13355f9`.

## Files changed

- `docs/MANUAL_DEPLOYMENT_UPDATE.md`: new operator source of truth.
- `tests/workflow/test_manual_deployment_runbook.py`: paths, links, CLI boundary,
  accepted identity and destructive/secret-shell regression.
- `README.md`: adds the handoff entry and explains that Git push does not deploy
  a Direct Upload Pages project.
- `docs/CLOUDFLARE_DEPLOYMENT.md`: routes routine operation to the companion
  runbook while retaining historical transaction evidence.
- `HANDOFF.md`: makes the runbook visible to the next maintainer.
- `docs/WORK_LOG.md`: records scope, non-mutations and the next-stage stop.

## Tests and reproducibility

| Command | Environment | Result | Evidence |
|---|---|---|---|
| project Python `-m pytest tests/workflow/test_manual_deployment_runbook.py -q` | Python 3.14 project venv | passed | 3 passed in 0.01 s |
| project Python `-m pytest tests/workflow -q` | Python 3.14 project venv | passed | 39 passed in 0.99 s |
| documented deployment/service modules `--help` | project venv | passed | all entry points and listed arguments parse |
| `workflow_gate.py ... --gate spec` | system Python stdlib | passed | specification gate PASS |
| `git diff --check` and focused secret scan | Git/rg | passed | no whitespace error or credential literal |

The first focused test invocation intentionally used system Python and reported
that pytest is not installed there. The required rerun used the repository's
documented project Python and passed; no system dependency was installed or
modified. During that rerun the path regression caught a nonexistent proposed
checksum helper, and the runbook was corrected to the repository's real
`sha256sum -c --quiet reference/original_checksums.sha256` command.

## Baseline/integrity checks

- Original sources: all historical untracked POP trees and PDF remain untouched
  and unstaged.
- Frozen outputs: no output, checksum manifest, gfile or golden response changed.
- Scientific conventions: no physics, numerics, COCOS, sign, normalization,
  `2*pi`, QPSI or qualified-domain change.
- External/runtime state: no Pages, DNS, Tunnel, Docker, database, backup,
  secret or filesystem-runtime mutation.
- Dependencies: none added or changed.

## Warnings and limitations

- Current image, bundle, deployment and private-state identities are a dated
  accepted snapshot. The runbook explicitly requires fresh inventory before a
  later mutation.
- A same-disk restore drill remains software-recovery evidence, not the M15
  physically independent/off-host backup.
- This task does not run a real release; it validates documentation against the
  existing executable command surface.

## Review handoff

Review `task-spec.md` against implementation ref
`b21a1a352e32757a51b9e6ca59e9ac06c13355f9`. Attack stale identifiers,
frontend/service boundary leakage, secret handling, destructive commands,
schema rollback claims, non-existent paths, CLI argument drift, Pages branch
constraints and whether a newcomer could mistake Git push for deployment. No
live mutation is needed or authorized.
