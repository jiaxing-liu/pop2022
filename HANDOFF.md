# Current handoff

## Current milestone

M9 `OFL-SVC-002` is acceptance-tested: the single Python Kernel now has a
production-shaped local FastAPI/SQLite/worker/artifact/backup/container boundary.
All F001–F014 adversarial findings are resolved.  M10 visual/product design is
next; no browser scientific implementation exists or is authorized.

## Branch and refs

- Current integration branch after handoff: `main`.
- Accepted predecessor: `python-kernel-contract-v1-accepted`
  (`707e55d9425098cd4c8c81d8fcc234d846f92521`).
- M9 specification: `89187aa76f7045694a6f6bb7ed380d188ea8f517`.
- Reviewed implementation: `eb3e2cb83498b2bac4096f7165a4984443e05f00`.
- Initial review evidence: `8c82db9f4ba3953087a35b235b2d1258623df547`.
- Final product repair: `521de478e4e5f6bbf1eca91a109a55d042571c65`.
- Acceptance-tested ref: `86f9f3e235b944123de43b0a4149be3b6e4deee3`.
- Acceptance tag after final evidence: `local-service-v1-accepted`.

## Completed

- Added strict exact-origin CORS, login CSRF, Argon2id authentication, digested
  bounded sessions, synchronizer CSRF, rate limits and owner-scoped APIs.
- Added synchronous serialized non-equilibrium preview plus idempotent queued
  exact/exact-GEQDSK requests with one exact-version worker.
- Added SQLite WAL schema v2, atomic state transitions, append-only events,
  leases, PID/start-ticks identity and cold-restore authority invalidation.
- Added Linux parent-death containment, hard monotonic timeout, cancellation,
  crash retry bounds and race-safe result publication.
- Added strict Kernel response validation, content-addressed immutable bundles,
  atomic DB authorization, download-time hash checks and full-store audit.
- Added online WAL/referenced-artifact backup, checksum verification and safe
  fresh-root restore.
- Added one pinned non-root/read-only/capability-free application image and
  Compose roles. Worker/backup have no network; API uses an internal bridge;
  production publishes no host port.
- Kept all equations, COCOS 3, signs, normalization, `2*pi`, qualified domain,
  original source files, reference outputs and canonical gfile unchanged.

## Tests

```text
Service boundary
45 passed in 7.51 s

Detached final repair replay at 521de47
45 passed in 7.65 s; tree clean before/after

Kernel + single-Kernel/workflow gates
49 passed in 88.02 s

Complete repository
437 passed, 1 skipped in 615.01 s

Original source checksums
PASS

Canonical gfile
878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

The single skip is the existing FreeGS 0.8.2 critical-point environment bound
to Python 3.12/NumPy 1.26.

## Container drill

- Hardened image:
  `sha256:884db8abdf8bc2ef141d101b21a4b8a61081dcabaabce7e6a6619d01d0037774`.
- API/worker ran as UID/GID 10001 with read-only root, no capabilities,
  no-new-privileges and PID limit 256; worker network was `none` and the origin
  bridge was actually internal.
- Schema/database/Kernel/prepared preview/exact worker/artifact storage readiness
  were all true after an explicit temporary 1 GiB low-water override.  The
  default 20 GiB correctly rejected the actual roughly 8 GiB test bind first.
- A real exact request succeeded on attempt 1 with frozen manifest
  `5a11b530c46b14dcb2df492ac38bbee80af5ce0442597cd39c5f59c40ce2291a`.
- Live integrity passed; the online backup verified seven files; fresh restore
  preserved the result, revoked every session and offlined every worker.
- Containers/network were removed. Evidence remains under
  `/tmp/ofl-m9-container-review.j85BZS` and contains only synthetic test secrets.

## Adversarial findings

- F001–F010 resolved: protected paths/read race, artifact-mount capacity,
  untracked child death, mutable events, backup parent, worker identity,
  restored authority, explicit short-password acknowledgement, origin egress
  and safe operator diagnostics.
- F011 resolved: cancel between spawn and PID registration no longer strands a
  job or child.
- F012 resolved: a data-root symlink cannot be resolved away before validation.
- F013 resolved: cancel immediately before DB success wins without a result link
  or worker crash.
- F014 resolved: Compose exposes an explicit disk threshold while retaining the
  20 GiB production default.
- Open Critical: 0. Open Major: 0.

## Known limitations and release blockers

- The campus desktop is one availability domain. M14/M15 still require a
  physically separate/off-host target, schedule, secret rotation and host-loss
  restore exercise.
- Rate limiting is process-local; the accepted deployment has one API process.
- Python 3.14.4, pinned numerical wheels and `OPENBLAS_NUM_THREADS=12` remain
  part of exact anchor qualification.
- Exact-X Q remains the named last-interior hold and the exact changed-current
  domain remains the frozen radius-0.02 ellipsoid.
- Cloudflare Pages/Tunnel/DNS and production credentials are not configured yet.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, qualified domain, preview/equilibrium labels or failure semantics.
- The single independently callable Python scientific Kernel without a reviewed
  ADR and new scientific qualification.
- Secret values: never print, commit, log, embed in browser assets or include in
  downloaded cases. Do not load repository `.env` outside the later explicit
  deployment task.

## Next recommended milestone

Start M10 on a new branch from `local-service-v1-accepted`:

1. inventory/install an appropriate UI/design capability before design work;
2. freeze information architecture, design tokens, plot language, responsive
   states, accessibility and honest preview/exact/offline semantics;
3. create desktop/mobile high-fidelity prototypes and run a detached aesthetic,
   accessibility and scientific-label adversarial review;
4. implement no product page until that design contract is accepted.

M10 must remain design-only. M11 will implement the site/Explorer against the
accepted service API; it must not port or duplicate the scientific Kernel.
