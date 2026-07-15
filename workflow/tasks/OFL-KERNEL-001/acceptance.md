# OFL-KERNEL-001 — acceptance

## Decision

PASS

## Accepted state

- Branch: `codex/kernel-facade-contracts-m8`
- Acceptance-tested ref: to be recorded by the acceptance-preparation commit
- Base: `single-python-kernel-architecture-accepted` / `d303665`
- Specification: `14c38d1`
- Reviewed implementation: `50b34e83d44a658a48e76533fbb084b40ecd9dcc`
- Repair: `41a7eb57b04453f7417df8ccf948cc03400d4149`
- New tag after final evidence commit: `python-kernel-contract-v1-accepted`
- Canonical gfile SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md`, commit `14c38d1` | pass |
| Implementation | `implementation-report.md`, implementation `50b34e8` | pass |
| Adversarial review | `adversarial-review.md`, six original Major and two Minor findings | pass as review evidence; acceptance initially blocked |
| Fix/re-review | `fix-report.md`, fix `41a7eb5`, F001–F009 detached replay | pass; all findings resolved |
| Final tests | Kernel 33-test suite, generated contracts/goldens, full 392-test repository, source/gfile integrity | pass |

## Completed

- Accepted one lazy, independently importable Python Kernel facade and v1
  version/migration policy without any outward service dependency.
- Accepted strict request identity/types and recursively immutable response
  truth, conventions, provenance, data and artifact metadata.
- Accepted operation-discriminated JSON Schema and transport-only TypeScript
  declarations with no browser scientific implementation.
- Accepted actual forward/preview/exact/exact-GEQDSK adapters, non-square direct
  comparisons, masked Jacobian semantics and named diagnostics-only failures.
- Accepted atomic, canonical-parent, symlink/traversal/tamper/overwrite-safe
  artifact bundles bound to request and manifest SHA-256.
- Accepted honest authorization: generic forward is reference-only; preview is
  not equilibrium; only the qualified exact path can authorize GEQDSK.

## Explicitly not completed

- No FastAPI/HTTP, authentication/session, job state, SQLite, worker process,
  Docker/Compose, Tunnel or backup implementation (M9/M14).
- No design system, site, Explorer, browser imports/exports/history or
  Cloudflare deployment (M10–M15).
- No second TypeScript/WASM/Pyodide scientific Kernel.
- No physical convention, exact current domain, numerical tolerance or frozen
  scientific baseline change.

## Findings and limitations

- Open Critical: 0
- Open Major: 0
- Accepted finding IDs: none
- Accepted M8 limitations: synchronous/non-thread-safe facade calls must be
  serialized per worker process; preview remains non-equilibrium; generic
  forward is not GEQDSK-authorized.
- Existing program limitations remain: exact-X Q last-interior hold, radius-0.02
  symmetric exact domain, one campus desktop availability domain and required
  off-host backup/restore drill before release.

## Reproduction

```bash
python scripts/generate_kernel_contracts.py --check
python scripts/generate_kernel_goldens.py --check
python -m pytest tests/kernel -q
python -m pytest -q
sha256sum -c --quiet reference/original_checksums.sha256
sha256sum output/symmetric_baseline/gfile
python scripts/workflow_gate.py validate \
  workflow/tasks/OFL-KERNEL-001/manifest.json --gate acceptance
```

Observed: Kernel `33 passed in 86.85 s`; complete repository `392 passed,
1 skipped in 622.39 s`.  The skip is the previously documented FreeGS
Python-3.12/NumPy-1.26 compatibility environment, not an M8 regression.

## Handoff and stop

`HANDOFF.md`, README, roadmap and work log identify M9 local service as next.
M8 stops at the Kernel boundary: no API/container/browser/deployment work is
part of this accepted state.
