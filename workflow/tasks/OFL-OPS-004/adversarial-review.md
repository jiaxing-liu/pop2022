# OFL-OPS-004 — adversarial review

## Review identity

- Reviewer/context: Codex operator-safety and newcomer-handoff adversary.
- Mode: role-separated.
- Base ref: `2876ce70eebf8d6e2c0abe52656dfcc7fb65132c`.
- Reviewed ref: `b21a1a352e32757a51b9e6ca59e9ac06c13355f9`.
- Review is read-only: yes; findings were recorded before any repair.
- Known independence limitation: same model/session, but the claim was
  reconstructed from the specification and attacks targeted the immutable
  implementation commit rather than the working-tree report.

## Claim reconstructed from specification

The implementation must let a newcomer update only the intended deployment
surface, using actual repository commands and current path evidence, while
never treating Git push as a Pages release, never disclosing/executing secrets,
never coupling a routine release to DNS/Tunnel mutation, never losing persistent
data during schema rollback and never changing the one-Kernel scientific
baseline.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Invented or drifted CLI | Parse `--help` for all listed modules/subcommands | project venv; deploy/rollback/remote/container/smoke/browser/backup commands | pass |
| Invalid Compose topology | Quiet config with accepted protected env file | `config --quiet`; services `api`, `worker` without profiles | pass |
| Missing/stale host state | `stat` and existence checks without reading values | runtime dirs `0750`, env `0600`, private dirs `0700`; both current state files exist | pass |
| Secret leakage | tracked-pattern count and fenced-shell scan | zero tracked token/password/Bearer matches; no secret-source command | pass |
| Destructive recovery | search code blocks and rollback semantics | no volume deletion, recursive runtime deletion or destructive Git command | pass |
| Shared-error science drift | original checksums, canonical gfile and architecture guard | 3,618 checksums pass; gfile `878f...78b5`; one Kernel PASS | pass |
| Release-tool regression | deployment and workflow tests | 53 Cloudflare tests and 39 workflow tests passed | pass |
| Newcomer copy/paste | read each fenced shell block literally | fake edited-file placeholder and scalar Compose prefix | F001, F002 |

## Findings

### OFL-OPS-004-F001 — Minor — nonexistent path in copyable stage block

- Status: open.
- Evidence: `web/src/path/to/edited-file` is intentionally illustrative but is
  located in a shell block whose other entries are literal.
- Violated requirement and impact: commands should match real paths; a newcomer
  may receive an immediate failure or substitute an overly broad stage command.
- Required correction: retain the real version paths in the block and put
  exact source-path staging in prose.
- Required regression: reject the placeholder from shell blocks.

### OFL-OPS-004-F002 — Minor — brittle scalar Compose command prefix

- Status: open.
- Evidence: `$COMPOSE` relies on shell word splitting of a scalar string.
- Violated requirement and impact: it works for current paths, but is a fragile
  operator pattern and fails safely only by accident if arguments gain spaces.
- Required correction: use a Bash array and `"${COMPOSE[@]}"` consistently.
- Required regression: require array declaration/expansion and reject scalar
  execution.

No Critical or Major finding was found.

## Scope and baseline audit

- Next milestone was not started: M15, reverse LCFS, registration, browser
  Kernel and infrastructure migration are absent.
- Frozen conventions/artifacts remain unchanged: original checksums, canonical
  gfile and one-Kernel guard pass; no science/output diff exists.
- Dependency/provenance review: no dependency change; current runtime identities
  are explicitly dated and require re-inventory before use.

## Review verdict

The change may proceed to a focused documentation repair. There is no blocking
finding, but both Minor copy/paste defects should be resolved because this
artifact exists specifically for newcomer handoff.
