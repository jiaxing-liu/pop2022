# Current handoff

## Current milestone

`OFL-RSP-004` is accepted with limitations and live at
`https://equilibrium.openfusionlab.com`. Both Target Shape Design and PF
Current Response now support bounded add/remove of mirrored pairs or
independent filaments.  The PF-current range is materially wider, while the
radius-`0.02` qualified certificate remains frozen and wider results are
explicitly experimental.  The browser remains a thin transport/visualization
client for one server-side Python Kernel.

Routine manual release and recovery steps are centralized in
[`docs/MANUAL_DEPLOYMENT_UPDATE.md`](docs/MANUAL_DEPLOYMENT_UPDATE.md). It
records the Pages Direct Upload plus campus-host container topology, current
outside-Git paths, separate frontend/service lanes, validation gates and
data-aware rollback. Re-inventory live identities before a future mutation;
the snapshot values are not reusable defaults.

## Branch and refs

- Current branch: `main`.
- Accepted repository ref: `474e32db6da556b5e0989a9a7df0e1fbb4036d1e`.
- Deployed web source ref: `651b15344987a5bc4fe446774c7a3f4675c9ffa7`.
- Service build ref: `c3b43443ca716229bb22803a7520205a8881f3ec`.
- Feature branch: `codex/experimental-pf-coil-topology` at `6c211c6`.
- Task base: `de775a63c663177d6bb5ee9acf58ccbbd57fbf4c`.
- Local merge ref: `d031432`.

## Completed

- Added topology editors to both modes: mirrored pairs or independent
  filaments, 2–16 current groups, at most 32 filaments and automatic validated
  matching-point minima.
- Expanded current sliders to at least ten response scales, ten percent of
  baseline current or `0.01`, with bounded typed exploration and visible
  qualified/experimental/high-risk `tau` tiers.
- Added a topology-bound experimental forward/exact Kernel path, service
  persistence, schema-4 storage and verified artifacts without adding a
  browser scientific solver.
- Kept qualified exact/production GEQDSK behavior unchanged. Experimental
  success is unqualified; nonlinear failure is atomic and publishes no stale
  result.
- Resolved five adversarial findings covering publication identity, independent
  topology evidence, artifact requirements, historical data/backup migration
  and an immutable Pages cache collision.
- Backed up and restored live data before replacement; deployed service 1.4.0,
  Kernel 1.2.0 and cache-safe web 1.3.1 without recreating the Tunnel.

## Tests and evidence

```text
complete Python: 642 passed, 1 inherited FreeGS skip in 1364.63 s
web unit: 89 passed; i18n catalogs 617/617 keys
local Chromium: 58 passed in 2.2 min
detached final re-review: 47 passed in 12.00 s
browser semantic parity: 8 Kernel-1.2.0 responses / 887 leaves; detached 2/2
production remote validation: PASS, 46 assets, service 1.4.0, Kernel 1.2.0
production protocol smoke: PASS in 82.83 s; all 8 exact artifacts verified
final production Chromium: 4 applicable passed / 2 mode-skipped in 294.94 s
production container evidence: 24/24 passed
backup/restore: 661 files verified; isolated schema-4 exact smoke PASS in 76.95 s
original checksums: all 3,618 passed
single-Kernel guard: PASS
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
Pages bundle: 58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135
service image: openfusionlab-equilibrium-service:1.4.0-rsp004-r2
image ID: sha256:6d4efb0976c2351fde2ea9876987918db6813d3a22a4772dfaaab3d0ca539331
```

## Known limitations and next-stage inputs

- The tested added-independent asymmetric forward baseline is full rank, but
  its experimental continuation currently fails the unchanged nonlinear gate
  atomically. Mirrored experimental exact is the proven success path.
- Target/experimental GEQDSK remains `production_ready=false`; it is not a
  general free-boundary certificate.
- Exact-X QPSI retains the documented last-strictly-interior boundary hold.
- Campus host/local disk/single worker remain one availability and capacity
  domain. Independent off-host backup and capacity/abuse qualification remain
  M15 work.

## Do not change

- Original sources/checksums, accepted Kernel 1.0.0 outputs and canonical
  gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, QPSI policy and accepted current-domain certificate.
- One independently callable Python Kernel; browser code remains transport,
  visualization and verified-download logic only.
- Secret values: never print, commit, log or embed them in client/downloads.

## Next recommended milestone

Perform M15 only as a new independent task using specification,
implementation, detached adversarial review, repair and acceptance. Begin with
off-host backup, capacity/abuse boundaries and release-security review. Do not
mix registration, broader reverse-LCFS physics or a second scientific Kernel
into this accepted release.

---

# Previous OFL-TARGET-002 handoff

## Current milestone

`OFL-TARGET-002` is accepted. The canonical-order asymmetric target failure is
fixed at `https://equilibrium.openfusionlab.com`; target results now provide
integrity-verified coil-current and complete artifact downloads plus an
explicitly requested experimental fixed-boundary GEQDSK. The service still uses
one server-side Python Kernel. No M15 work has started.

## Branch and refs

- Accepted evidence ref:
  `1b50a2fcae471a90477cbf4de1145e45a39c9787`.
- Final repair/test ref:
  `225e7e9b6d711fd3d10f3edc47c54d71a138a9bb`.
- Target artifact release branch: `codex/target-artifacts-hotfix`.
- Frozen release tag after merge: `target-design-artifacts-v1-accepted`.

## Completed

- Replaced order-sensitive asymmetric topology comparison with exact,
  duplicate-safe current-group set membership; all four presets pass real
  Kernel/service solves.
- Added a prominent verified PF-current CSV and verified complete artifact
  list. Opt-in GEQDSK publishes gfile, metadata and components atomically with
  explicit `R0=1.7 m`, `B0=3.2 T`, COCOS 3 and
  `production_ready=false`.
- Resolved six adversarial Major findings covering stale results, artifact
  destination/request binding, Pages propagation, cross-runtime config
  identity and expanded-list overflow.
- Deployed service 1.2.0 and Pages v1.1.2. Public Chromium completed the real
  asymmetric normal/export/download journey; both independent readers parsed
  the downloaded non-square gfile.
- Preserved every original checksum, the single-Kernel architecture, all frozen
  physical conventions and the canonical Stage-2.5 gfile.

## Tests and evidence

```text
complete Python: 621 passed, 1 inherited FreeGS skip in 910.44 s
target service: 33 passed in 293.36 s
web unit: 77 passed
local Chromium: 46 passed
web production build: 253189 B raw / 79301 B gzip eager
production remote validation: PASS, 34 assets, Kernel 1.0.0
production Chromium: 4 applicable passed in 195.93 s
live gfile: FreeQDSK 0.5.2 and eqdsk 0.8.0 PASS; NW=65, NH=67
original checksums: all 3,618 passed
single-Kernel guard: PASS
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
Pages bundle: cb1efb6a0abce04edea6f2ae151220f84401bd5dac0c9e8a70e02e7df0ecce39
```

## Known limitations and next-stage inputs

- Target GEQDSK is an experimental fixed-boundary research export using an
  explicit demonstration scale. It is not free-boundary or production-ready.
- The asymmetric PF response condition number is about `1.16e10`; rank and
  residual gates pass, but small perturbations can be amplified in solved coil
  currents. This warning is unrelated to the repaired identity bug.
- Exact-X QPSI retains the documented last-interior endpoint policy.
- Campus host/local disk/single worker, off-host backup, capacity boundary and
  token rotation remain independent M15 work. M15 has not started.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, QPSI policy and accepted current-domain certificate.
- One independently callable Python Kernel; browser code remains transport,
  visualization and verified-download logic only.
- Secret values: never print, commit, log or embed them in client/downloads.

## Next recommended milestone

Start M15 only as a new task/branch with the same specification, implementation,
detached adversarial review, repair and acceptance workflow. Do not fold M15,
registration, a second Kernel or broader physics into this accepted release.

---

# Previous OFL-DOMAIN-002 handoff

## Current milestone

`OFL-DOMAIN-002` is accepted. The two-mode Equilibrium Explorer is live
primarily at `https://equilibrium.openfusionlab.com`; the root host preserves
path, query and fragment while redirecting to that product origin. Protected
compute continues through `https://api.openfusionlab.com` to the same single
server-side Python Kernel. No browser scientific solver exists and M15 has not
started.

## Branch and refs

- Release branch `codex/equilibrium-subdomain-deployment` was fast-forwarded
  into `main` on 2026-07-17.
- Accepted predecessor: `bf07ab4317c30fdbd2825ef4fe984f46c371b740`.
- Implementation review ref: `965a768`.
- Partial-journal repair ref: `dba0602`.
- Accepted evidence ref:
  `308c874aa0027b82ad7012de26a59a65bb9fc0bf`.
- Acceptance/handoff commit:
  `1737bd582124e9de8383834b657aafe0cdc461a8`.
- Frozen release tag: `equilibrium-two-mode-v1-accepted`.

## Completed

- Released PF-current response and four-family target-shape forward design at
  the product subdomain; the legacy root performs only a compatibility redirect.
- Upgraded the local API/worker to service 1.1.0/schema 3 while retaining Kernel
  1.0.0, one networkless worker, no origin host port and exact two-origin CORS.
- Preserved 24 jobs and 13 artifact bundles; database integrity is OK and zero
  jobs are active.
- Verified an 88-file online backup and networkless fresh-root restore before
  migration.
- Qualified real current exact/GEQDSK and target forward/artifact journeys,
  responsive behavior, accessibility and connector outage at the final origin.
- Rehearsed Pages, task-domain/CNAME and predecessor deployment rollback, then
  restored through a fresh inventory/plan/journal and repeated live checks.
- Repaired the detached review's one Major partial-journal recovery defect;
  interrupted create/read/delete response paths now resume idempotently and
  reject drift or cross-migration journals.
- Preserved every original checksum, frozen physics convention, canonical
  GEQDSK byte and unrelated Cloudflare record.

## Tests and evidence

```text
complete Python after repair: 606 passed, 1 inherited FreeGS skip in 639.23 s
deployment + single-Kernel focused suite: 122 passed
partial-operation repair suite: 14 passed
workflow suite: 36 passed
web unit: 75 passed
local Chromium: 45 passed
web production build: passed; eager JS 252896 B raw / 79240 B gzip
production remote validation: PASS, 34 assets, Kernel 1.0.0
production Chromium: 4 applicable passed in 111.07 s
connector outage Chromium: 2 applicable passed in 6.36 s
production container evidence: 24/24 passed
backup/restore and complete rollback/restoration: passed
original checksums: all 3,618 passed
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
Pages bundle: 76ec52316ee256dbc36587c5754187ed818cb87c59df11286d9de47a4d90b44e
```

## Known limitations and next-stage inputs

- The campus desktop, local disk and single exact worker are one availability
  and capacity domain. M15 must qualify a physically separate encrypted backup
  and the intended protected-beta/public capacity boundary.
- The deployment token disclosed through the operator channel must be revoked or
  rotated and narrowed before M15; it is not required for Pages serving or
  Tunnel runtime.
- Registration is deliberately absent. Compute remains one protected-operator
  beta while public documentation and frozen examples remain public.
- The bounded changed-current domain and exact-X QPSI last-interior endpoint
  policy remain explicit scientific limitations.
- The optional FreeGS 0.8.2 comparison remains skipped under Python 3.14/NumPy 2;
  accepted independent physics and GEQDSK evidence does not depend on it.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, accepted current-domain certificate and failure semantics.
- Single independently callable Python scientific Kernel; browser code remains
  transport, visualization and verified-download logic only.
- Secret values: never print, commit, log, pass as command literals or embed in
  browser/static/downloaded artifacts.

## Next recommended milestone

Start M15 only as a new task/branch and repeat specification, clean-environment
implementation evidence, detached scientific/security/UI attack, repair and
acceptance. Its first work is token rotation, physically separate backup and
capacity qualification. Do not add a second Kernel, registration, broader
physics or product features inside that review.

---

# Previous M14 handoff

## Current milestone

M14 `OFL-DEPLOY-001` is accepted with limitations. The immutable static client
is live at `https://openfusionlab.com`; protected compute reaches the same
server-side Python scientific Kernel through the outbound-only Tunnel at
`https://api.openfusionlab.com`. Preview, final exact/download, connector/API
outage, Pages rollback and the complete domain/API inverse/restore passed. There
is no browser scientific solver and M15 has not started.

## Branch and refs

- Merged branch: `codex/cloudflare-deployment-m14`; fast-forward merge into
  `main` completed on 2026-07-17.
- Accepted base/tag: `b5e645e`, `browser-qualification-v1-accepted`.
- Final accepted code/evidence ref:
  `ae1414b8bb81af627b8c568388d2a90db80ad125`.
- Final dotenv-contract repair: `4d75dbf57f189d5c1e49856a84e15c2ef218b7e0`.
- Acceptance tag: `cloudflare-deployment-v1-accepted`.

## Completed

- Pinned application and cloudflared images; API/worker read-only and non-root;
  production API has no host port and worker has no network.
- Online 37-file backup and fresh-root restore; a new 78.96-second exact smoke
  independently verified all eight restored artifacts.
- One task-created Direct Upload Pages project; canonical deployment
  `924c0ad0-2bbc-4110-ae3d-ca5a5078d96a`; 37-file bundle
  `2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3`.
- One healthy remotely managed `openfusionlab-api` Tunnel with exact API ingress
  then 404; final inventory has eight DNS records and all original MX/TXT and
  unrelated records are unchanged.
- Final no-port/apex-only-CORS container evidence passes 24/24 checks. Remote
  HTTPS/assets/headers/CORS validates 34 served files and Kernel 1.0.0.
- Public exact protocol smoke completes login/CSRF/preview/exact-GEQDSK and
  verifies 8/8 artifact bytes in 83.71 s. Final same-site Chromium completes
  exact/manifest/files/ZIP/axe/responsive qualification in 86.48 s.
- Connector outage and API-DNS outage remain truthful with no stale success.
- Pages rollback, two partial domain recoveries and the full strict inverse were
  exercised. DNS moved 8 → 7 → 6 → 7 → 8, then final live qualification passed.
- Findings F001–F022 Major and F023 Minor are all resolved. No science/original
  source, COCOS, sign, normalization, `2*pi`, QPSI or accepted domain changed.

## Tests and evidence

```text
complete Python: 567 passed, 1 documented FreeGS environment skip in 624.32 s
deployment + container + GEQDSK provenance: 113 passed
focused F001-F012 mutations: 16 passed, 79 deselected
web unit: 65 passed
local Chromium: 41 passed
workflow acceptance gate: PASS; 36 workflow tests passed
production remote validation: PASS, 34 assets, Kernel 1.0.0
production protocol smoke: PASS, 83.71 s, 8/8 artifacts
production Chromium: PASS, 2 applicable passed / 2 mode-skipped, 86.48 s
connector/API-DNS outage: PASS
full domain/API rollback and restoration: PASS
web eager JS: 251,570 B raw / 78,969 B gzip
asset bundle: 2df7abb1f28decf4af99b6738ac8fce457a3162321f6230f13dca09b49f54ae3
original checksums: all 3,618 passed
tracked API-token/password values: zero matches in 572 files
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

## Known limitations

- Revoke/rotate the Cloudflare API token disclosed in the operator conversation
  and replace it with a narrower account/zone-scoped token before M15. Runtime
  Pages delivery and the Tunnel connector do not depend on that API token.
- The campus desktop, local disk and one exact worker are one availability and
  capacity domain. M15 must qualify a physically separate encrypted backup and
  the intended beta/public capacity boundary.
- Existing bounded-current and exact-X QPSI scientific limitations remain.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, current-domain certificate and failure semantics.
- Single independently callable Python scientific Kernel.
- Secret values: never print, commit, log, pass as command literals or embed in
  static/browser artifacts.

## Next recommended milestone

Perform an independent M15 release review from clean environments. Begin by
rotating/narrowing the API token and establishing a physically separate backup,
then replay science, restore/migration, cross-browser, security, capacity,
licenses, live domain/auth/TLS/headers and rollback. Do not add product features
or a second scientific Kernel during that review.

---

# Previous M13 handoff

## Current milestone

M13 `OFL-QA-001` is accepted after detached adversarial repair. Live Python
Kernel-to-browser parity, service/GEQDSK boundaries, Chromium/Firefox/WebKit,
accessibility, visual and performance budgets are frozen. M14 Cloudflare/static
site plus outbound Tunnel deployment is active next. There is one Python
scientific Kernel and no browser scientific implementation.

## Branch and refs

- Development branch: `codex/browser-qualification-m13`.
- Accepted predecessor: `local-data-v1-accepted` at `9d8f3b9`.
- M13 spec/amendment: `504f7c7`, `b377b94`.
- Initial implementation/report: `92df782`, `a39b5db`.
- Initial review: `e64a5eb`.
- Repair: `4d130c0`.
- Re-review record: `55a0e65`.
- Intended tag: `browser-qualification-v1-accepted`.

## Completed

- Regenerate eight live Kernel responses and real artifact bundles; compare 858
  semantic leaves and ten asymmetric rectangular-grid samples.
- Strictly bind response artifacts to the signed manifest and verify every byte.
- Split public/bootstrap, Explorer, validator, data and packaging modules; eager
  JavaScript is 251,570 B raw / 78,969 B gzip.
- Qualify actual login, preview, exact, stale, failure, cancel, verified data,
  import/history and exact-GEQDSK in Chromium, Firefox and WebKit.
- Run full A/AA axe states, keyboard, touch, reduced motion, 640x512 reflow and
  manually inspect six project-specific cross-engine images.
- Freeze cold-context page, preview, exact, cancel, ZIP/import/history and heap
  budgets with machine-readable PASS/FAIL evidence.
- Pin WebKit to the official Playwright 1.61.1 image digest and use a read-only
  repository mount.
- Keep COCOS 3, signs, normalization, `2*pi`, current domain, source files,
  accepted outputs and canonical gfile unchanged.

## Tests

```text
python scripts/run_browser_qualification.py: PASS, 12/12 gates
live parity: 8 responses / 858 leaves
web unit: 65 passed
strict Chromium: 41 passed
Chromium + Firefox qualification: 15 passed
digest-pinned WebKit: 7 passed
service / external GEQDSK: 62 / 13 passed
complete Python: 456 passed, 1 inherited FreeGS environment skip in 618.51 s
original checksums: all 3,618 passed
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

Final cold-context/runtime values: DCL p95 47.5 ms; FCP p95 152 ms; preview
dispatch p95 200.82 ms; response-visible p95 16.02 ms; exact admission 81.46 ms;
cancel terminal 353.51 ms; heap growth 2.74 MiB.

## Adversarial findings

- F001 resolved: response and signed manifest descriptor sets are identical.
- F002 resolved: actual login and all named full A/AA states run in every engine.
- F003 resolved: each Home timing sample uses a fresh browser context.
- F004 resolved: WebKit command uses exact tag plus SHA-256 digest.
- F005 resolved: a failed one-command gate atomically writes the failed step.
- Open Critical/Major/Minor: 0/0/0.

## Known limitations

- One qualified interactive case and bounded M6 current domain; no unrestricted
  free-boundary claim.
- Exact-X GEQDSK Q remains the documented last-interior hold.
- Imported hashes are integrity evidence, not server authorization.
- Automated axe is not complete WCAG certification.
- Campus desktop plus one exact worker remains one availability domain.
- Raw POP directories/PDF are immutable untracked inputs and must never be
  staged, edited, moved or deleted.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, domain certificate and failure semantics.
- Single independently callable Python scientific Kernel.
- Secret values: never print, commit, log or embed them in browser assets.

## Next recommended milestone

M14 must first inventory current Cloudflare/account/DNS/Pages/Tunnel state using
redacted `.env` parsing, freeze rollback and least-privilege scope, then deploy
immutable static/API previews. Promote only after HTTPS, headers, auth, outage,
exact-job, backup/restore and rollback evidence passes. M15 performs a separate
production adversarial release review.
