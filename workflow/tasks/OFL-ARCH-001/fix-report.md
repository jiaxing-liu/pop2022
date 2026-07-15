# OFL-ARCH-001 — fix and re-review report

## Fix commit

- Commit: `497b8419e460df9b1d58df3dc77e13069a48e757`
- Reviewed implementation ref: `6ff197250aec5b62f19bba2ab65e918d8b2340f6`

## Finding disposition

| Finding | Change | Regression | Re-review evidence | Final state |
|---|---|---|---|---|
| F001 | worker supervises a disposable spawned process; monotonic 15-minute deadline, terminate/10-second/kill/reap and no-publication state | required-phrase mutation and focused source assertions | detached replay found child, deadline and force-kill contract | resolved |
| F002 | unexposed `origin_net` is explicit; only API/cloudflared join; worker/backup use no network | removal mutation fails checker | detached source assertions and checker pass | resolved |
| F003 | required idempotency key/request hash semantics; 409/429; global 4, owner 2, attempts 2 | every required limit/idempotency mutation fails | detached replay found all bounds and response behavior | resolved |
| F004 | `__Host-` session, exact credentialed origins, null/wildcard rejection, CSRF binding and proxy rules | cookie/origin phrase mutations fail | detached replay found cookie, null-origin and CSRF contract | resolved |
| F005 | fixed non-root users, read-only root, all capabilities dropped, no-new-privileges and per-service mounts/secrets | each hardening invariant is mutation tested | detached replay found all privilege controls | resolved |
| F006 | validator scans all supplied architecture/plan text for non-empty protected assignments | original sentinel document mutation | detached sentinel is rejected with named secret error | resolved |

## Adjacent-path audit

- Deadline review also covered container OOM/native crash, parent heartbeat,
  orphan process groups, attempt policy and atomic publication.
- Network review also covered API host publishing, cloudflared egress, worker and
  backup internet/API reachability and Docker-socket mounts.
- Idempotency review covered lost responses, conflicting content, infrastructure
  retry versus scientific failure and per-owner/global bounds.
- Auth review covered login/logout, session expiry during jobs, cookie digest
  storage, exact origins, preflight, forwarding headers and optional Access.
- Recovery review added out-of-band secret reprovision/rotation; raw passwords
  remain excluded from backups.
- The secret guard scans sentinel assignments only and does not embed or inspect
  any real credential.

## Final tests

| Command | Result | Evidence |
|---|---|---|
| `python scripts/check_single_kernel_architecture.py` | passed | 45 rows, one Kernel, one worker, zero errors |
| `python -m pytest tests/workflow/test_single_kernel_architecture.py tests/workflow/test_workflow_gate.py -q` | passed | 16 passed in 0.78 s in detached fix tree |
| detached focused F001–F006 replay | passed | all six required contracts present and sentinel secret rejected |
| `git diff 6ff1972..497b841 --check` | passed | no whitespace errors |

## Remaining minor findings/limitations

- None inside this specification milestone.  Actual child supervision,
  container security, backup restore and auth behavior remain mandatory M9
  implementation tests, not claims that they already exist.

## Re-review verdict

The six original failures are no longer reproducible.  The repaired
architecture is internally implementable, and no critical or major finding
remains open.  Proceed to final repository tests and acceptance; do not start
the M8 Kernel facade inside this task.
