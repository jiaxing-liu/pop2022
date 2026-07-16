# OFL-DOMAIN-002 — implementation report

## Implemented outcome

The accepted two-mode Equilibrium Explorer is now served primarily at
`https://equilibrium.openfusionlab.com`. Cloudflare Pages serves the static
client, `https://api.openfusionlab.com` retains the existing outbound Tunnel,
and the campus host retains one API plus one networkless Python Kernel worker.
The legacy root host performs an exact client redirect to the primary host while
preserving path, query and fragment.

No scientific equation, normalization, sign, COCOS convention, `2*pi` factor,
accepted current domain, QPSI method, original source or canonical GEQDSK byte
was changed.

## Reversible external-state implementation

- `deployment/site_domain_migration.py` takes a fresh private inventory, writes
  a redacted hash-bound plan, writes a private inverse journal before its first
  Cloudflare mutation, and may create/delete only the exact task-owned Pages
  association and proxied
  `equilibrium.openfusionlab.com -> openfusionlab.pages.dev` CNAME.
- Any canonical Pages, target record, unrelated DNS, root-domain or API-domain
  drift fails closed. The root, API, MX/TXT records, Tunnel and historical Pages
  deployments are never deleted by this migration.
- The final 37-file bundle identity is
  `76ec52316ee256dbc36587c5754187ed818cb87c59df11286d9de47a4d90b44e`;
  independent remote validation fetched and hashed 34 served assets.
- Final Cloudflare inventory contains one Pages project, nine DNS records and
  three existing Tunnel records. Its redacted snapshot SHA-256 is
  `6db8f22d9ec2efd2f4077e809cabfa6a679b5fec7740593d0276960566200d02`.

## Local service upgrade and data preservation

- A verified online pre-schema-3 backup is stored outside Git at
  `runtime/openfusionlab-backups/domain002-pre-schema3-20260717T0625Z`.
  Verification covered 88 files. A separate fresh-root restore drill at
  `runtime/restore-drills/domain002-pre-schema3-20260717T0625Z` passed
  networkless read-only integrity.
- Concurrent API/worker startup exposed a real schema-migration race. Commit
  `822efa6` serializes cross-process migrations with a data-root `flock`; an
  eight-constructor concurrency regression proves maximum migration concurrency
  is one.
- The minimal image exposed a real artifact-publication dependency on the `git`
  executable. Commit `3b20939` uses validated `OFL_BUILD_GIT_COMMIT` provenance
  first and preserves artifacts when Git is absent.
- The deployed image is
  `openfusionlab-equilibrium-service:1.1.0-domain002-fix1`, image ID
  `sha256:bdc9cac3f9571f9480510e1d85e421665ad17c25b21d24bf67858f2f424a2c6e`,
  built from service commit `3b20939495baf27f73f157e3520aa368e95ae546`.
- Final readiness reports service 1.1.0, Kernel 1.0.0 and schema 3. Database
  summary is 24 jobs, zero active jobs, 13 artifact bundles and SQLite
  `integrity_check=ok`. Container evidence passes 24/24 checks: no host port,
  one worker, worker `network_mode:none`, read-only/non-root/capability-dropped
  containers and exact root/new-origin CORS.

## Live browser and rollback evidence

| Gate | Result |
|---|---|
| Final remote assets/API | 34 assets, Kernel 1.0.0, HTTPS/headers/CSP/cache/SPA/readiness passed |
| Production Chromium | 4 applicable passed, 2 mode-skipped in 111.07 s |
| Current-response workflow | login, preview, real exact solve, manifest/per-file verification, ZIP and exact GEQDSK passed |
| Target-shape workflow | real Python forward solve, warning truth, diagnostics and artifact download passed; GEQDSK remained blocked |
| Legacy root | route/query/fragment preservation passed in real Chromium |
| Connector outage | 2 applicable passed, 4 mode-skipped in 6.36 s; no stale result/export success |
| Accessibility | serious/critical Axe scan passed after polarity text contrast repair |
| Rollback | latest Pages inverse, task domain/CNAME inverse and migration-predecessor Pages inverse passed |
| Restoration | fresh inventory/plan/journal recreated final Pages/domain state and repeated remote/Chromium qualification |

The first rollback attempt after a later Pages deploy was deliberately rejected
because the domain journal's canonical deployment identity had drifted. The safe
sequence restored that exact Pages identity, applied the recorded domain inverse,
then rolled back the original Pages deployment. This fail-closed behavior and
the successful restoration are retained as release evidence.

## Defects found during implementation

| Ref | Severity | Resolution |
|---|---|---|
| implementation race | Major | serialize SQLite schema migrations across API/worker processes (`822efa6`) |
| minimal image artifact loss | Major | env-first build provenance and missing-Git handling (`3b20939`) |
| result current contrast | Serious accessibility | use AA text tokens while retaining plot coil colors (`0bac67e`) |
| canonical-link architecture false failure | Guard defect | parse actual resource-bearing HTML attributes and separately freeze the exact canonical origin (`965a768`) |

Each repair has an independent regression. None alters physics or frozen data.

## Verification

| Command/gate | Result |
|---|---|
| `python -m pytest` | 600 passed, 1 documented FreeGS environment skip in 637.46 s |
| `npm run test:unit` | 15 files, 75 tests passed |
| `npm run test:e2e` | 45 Chromium tests passed in 1.6 min |
| `npm run build` | production build and performance budgets passed; eager 252896 B raw / 79240 B gzip |
| `python scripts/check_single_kernel_architecture.py` | pass; one Python Kernel, no browser scientific rewrite, concurrency one |
| `sha256sum -c --quiet reference/original_checksums.sha256` | all 3,618 frozen entries passed |
| `sha256sum output/symmetric_baseline/gfile` | unchanged `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| production container evidence | 24/24 passed |

The single skip is the inherited FreeGS 0.8.2 critical-point incompatibility
with Python 3.14/NumPy 2; frozen independent GEQDSK/physics evidence does not
depend on that optional execution path.

## Implementation refs

- Specification: `7602f64`
- Domain migration: `f70a30d`
- Origin/browser qualification: `aa2a84c`
- Schema race repair: `822efa6`
- Minimal-image artifact repair: `3b20939`
- Accessibility repair: `0bac67e`
- Legacy redirect online regression: `7a57707`
- Architecture-guard repair and implementation review ref: `965a768`

Fresh detached review must reconstruct the external-state and truth boundaries
from `bf07ab4..965a768`, treat this report only as a claim, and attack journal
ownership/drift, CORS/origin constraints, backup/migration concurrency, minimal
runtime dependencies, stale-success behavior, both scientific workflows,
artifact integrity, redirect safety, secret hygiene and rollback restoration.
