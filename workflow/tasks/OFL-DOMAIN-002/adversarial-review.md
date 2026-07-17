# OFL-DOMAIN-002 — detached adversarial review

## Review boundary

- Reviewed ref: `965a768`
- Base ref: `bf07ab4317c30fdbd2825ef4fe984f46c371b740`
- Detached worktree: `/tmp/ofl-domain-review-965a-20260717`
- Mode: specification-first, detached and read-only

The review used the task specification and the actual 26-file diff. The
implementation report was not used as correctness evidence. Frozen physics was
checked by changed-path inspection: no equilibrium basis, Green function,
free-boundary response, GEQDSK/COCOS/QPSI, units or sign implementation changed.
The detached tree remained clean.

## Adversarial checks

1. Reconstructed the Cloudflare precondition and ownership model from code:
   unique Direct Upload project, exact canonical deployment, root/API
   preservation, complete DNS comparison, target A/AAAA/CNAME conflicts and
   private journal-before-write ordering.
2. Attacked plan and rollback with conflicting A/AAAA/CNAME, changed task-owned
   record, unrelated DNS drift, canonical deployment drift and Pages-domain
   ambiguity.
3. Injected failure after Pages-domain creation but before explicit DNS creation,
   then attempted the documented inverse using the durable `applying` journal.
4. Inspected a second failure point between DNS deletion and Pages-domain
   deletion during rollback.
5. Reviewed the API/worker migration lock, lock-file type/symlink behavior,
   eight-constructor test, WAL migration transaction and data preservation.
6. Reviewed minimal-image provenance for missing/invalid Git, artifact install
   behavior and release container build-commit enforcement.
7. Attacked legacy navigation with lookalike origins and path/query/fragment;
   inspected CORS host validation, foreign-origin detection, HSTS/CSP and exact
   primary canonical metadata.
8. Reviewed both live browser flows for stale-success, target forward-only
   GEQDSK blocking, artifact download verification, Axe coverage and result
   polarity text contrast.
9. Scanned the diff for credentials/token material and confirmed the only token
   assignment is a marked unit-test sentinel.

Detached targeted tests passed: 44 deployment/database/output/architecture
tests in 2.58 seconds. The injected partial-apply attack reproduced the failure
below with `ReleaseError: target domain state is not a completed task-owned
migration`.

## Finding

### DOMAIN-F001 — Major — partial domain mutations cannot be recovered from their durable journals

`apply_command` writes a good pre-write journal and advances `domain_created`
and `dns_created` incrementally. However, `rollback_command` accepts only a
source journal whose status is `succeeded` and whose two flags are both true.
If explicit DNS creation, certificate activation or a postcondition fails after
the Pages association exists, the journal remains `applying` and the only
inverse command refuses it.

The rollback path has the same resume gap. It records `dns_removed=true` before
deleting the Pages association, but a later failure leaves an `applying`
rollback journal. Re-running from the successful source journal fails because
the exact target CNAME is already absent; the rollback journal itself is not
accepted as resumable input.

Evidence: injected failure immediately before `POST /dns_records` produced an
`applying` source with `domain_created=true`, `dns_created=false`; the inverse
raised the error above without removing the task-created Pages domain.

Required action: make the inverse idempotently recover both partial apply and
partial rollback states. It must bind the source-state digest, distinguish
already-absent from drifted resources, delete only causally task-owned exact
state, preserve all unrelated DNS/root/API state, and add failure-injection
regressions for every write boundary.

## Verdict

The deployed current state, one-Kernel boundary, browser truth, physical
conventions and successful happy-path rollback are sound. `DOMAIN-F001` blocks
acceptance because an interrupted external mutation is exactly when the durable
journal must be useful. Repair it in a separate commit, re-run its adjacent
mutation tests and the complete repository, then re-review the original attack.

## Detached re-review of `dba0602`

A second detached tree at `/tmp/ofl-domain-rereview-dba0602-20260717` replayed
the original attack and adjacent response-loss boundaries. Three partial apply
states (domain POST, DNS POST and activation read), two partial inverse states
(DNS DELETE and Pages-domain DELETE) all returned to the exact frozen baseline.
A rollback journal with a different source digest was rejected. Six focused
attacks passed in 0.12 seconds; 33 domain/remote/architecture tests passed in
0.38 seconds; the tracked detached tree remained clean.

The repair preserves target ownership and unrelated-state comparisons, rejects
resource reappearance after a recorded removal and introduces no new external
write, browser solver or scientific change. No Critical, Major, Minor or Nit
finding remains open.
