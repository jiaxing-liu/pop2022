# OFL-DOMAIN-002 — adversarial repair report

Repair commit: `dba0602`

## DOMAIN-F001 resolution

The domain inverse is now a resumable state machine rather than a
success-only happy-path inverse.

- `apply_command` records `domain_create_started` and `dns_create_started`
  before the corresponding external request. This closes the response-loss gap
  between a Cloudflare mutation and its completion flag.
- `rollback_command` accepts both `applying` and `succeeded` task migration
  journals. It reconstructs ownership from the pre-migration absence, started/
  completed flags and exact live projection while still comparing all unrelated
  DNS and Pages state to the frozen baseline.
- A pre-existing rollback journal is loaded only when its source-state SHA-256,
  account, zone and target host exactly match. A journal from another migration
  is rejected.
- DNS/domain resources that are already absent after a lost DELETE response are
  recorded as completed and the inverse continues. A resource that reappears
  after a recorded removal, an extra/wrong target record, canonical drift or
  unrelated state change still fails closed.
- The source journal and inverse journal must be different files, preventing
  accidental destruction of the ownership record.

## Failure-injection regressions

The test fake mutates external state and then loses the response at every
relevant boundary:

1. Pages-domain POST response loss before `domain_created` is recorded;
2. DNS POST response loss before `dns_created` is recorded;
3. activation/read-back failure after both resources exist;
4. DNS DELETE response loss before `dns_removed` is recorded;
5. Pages-domain DELETE response loss before `domain_removed` is recorded;
6. resume with a rollback journal bound to another source migration.

All five recoverable interruptions return exactly to the frozen Pages/DNS
baseline. The cross-migration journal is rejected.

## Tests

| Command | Result |
|---|---|
| `python -m pytest tests/deployment/test_site_domain_migration.py -q` | 14 passed in 0.20 s |
| `python -m pytest tests/deployment tests/workflow/test_single_kernel_architecture.py -q` | 122 passed in 0.52 s |
| `git diff --check` | passed |

## Scientific and production impact

None. This repair changes only external-state recovery logic and its fakes. It
does not touch the deployed Pages bundle, running container image, database,
Tunnel, CORS, original inputs, equations, normalization, signs, COCOS, `2*pi`,
QPSI or canonical GEQDSK. The currently active domain remains unchanged; the
repair governs future rollback/recovery invocations.

## Re-review handoff

In a new detached tree at `dba0602`, replay the original partial-apply attack,
interrupt each DELETE after the remote mutation but before local flag update,
attempt cross-source resume and resource reappearance, and verify the tree
remains clean. Acceptance still requires the complete repository and frozen
integrity gates after re-review.
