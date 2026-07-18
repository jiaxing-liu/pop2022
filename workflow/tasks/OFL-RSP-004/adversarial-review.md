# OFL-RSP-004 — adversarial review

## Review identity

- Reviewer/context: Codex role-separated read-only audit in
  `/tmp/ofl-rsp004-review`.
- Mode: detached.
- Base ref: `de775a63c663177d6bb5ee9acf58ccbbd57fbf4c`.
- Reviewed ref: `0163275788f714bbae4543ddec6c0c54f20b3dce`.
- Review is read-only: yes; the detached tree remained at the implementation
  object while findings were recorded in the owner worktree.
- Independence limitation: the same execution identity performed the
  role-separated review.  Independence comes from the immutable review tree,
  request/result mutation attacks and separate service/browser validation
  boundaries, not from a second external model.

## Claim reconstructed from the specification

The change must keep the radius-`0.02` qualified exact and production GEQDSK
path byte/semantics stable, while adding a separately labelled experimental
continuation path for materially larger prescribed currents.  Both Explorer
modes must admit bounded complete mirrored pairs or independent filaments,
derive deterministic group identity, fail atomically, and publish only
request/topology-bound results and verified artifacts through the one Python
Kernel.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Scope and frozen-path audit | Inspected `de775a6..0163275`, Kernel operation routing, qualified exact branch and GEQDSK eligibility | additive `experimental_exact`; qualified `exact`/`exact_geqdsk` remain separate | pass |
| Diff hygiene | `git diff --check de775a6..0163275` | no whitespace errors | pass |
| Dynamic topology reconstruction | Traced compact request through browser validation, service canonicalization and Kernel case loading; inspected reversed-filament attacks | deterministic trusted-first/numeric order; complete mirrored groups and independent same-name groups enforced | pass |
| Transport object-key order | Reordered current mappings and compared explicit `group_ids` ordering contract | object order is ignored; explicit vector order remains authoritative | pass |
| Worker publication binding | Compared admitted `job.request` with `load_and_validate_response` arguments and dynamic response checks | request SHA is checked, but admitted case hash/ID and group order are not independently supplied to the validator | RSP004-F001 |
| Independent topology end-to-end evidence | Searched real Kernel and Playwright tests for an added independent filament | reconstruction/unit coverage exists; real added-independent experimental exact and UI add/remove solve are absent | RSP004-F002 |
| Artifact-output contract | Executed/traced `KernelFacade.execute` admission rule against capability metadata and experimental writer | `experimental_exact` is advertised artifact-required but can succeed without an artifact destination | RSP004-F003 |
| Truth and stale-result audit | Traced reducer revision checks, baseline locks, experimental truth, failure paths and download eligibility | old results are retained only as stale; experimental success is unqualified and cannot use production GEQDSK | pass |
| Range/tier audit | Recomputed `tau`, slider span and typed limit from source/tests | radius `0.02` frozen; slider reaches max of ten scales, ten percent or `0.01`; typed `abs(delta)<=1000` | pass |
| UI/accessibility audit | Inspected both topology editors, job locks, bilingual labels, accepted screenshots and Playwright state matrix | mirrored path covered at accepted viewports; independent browser branch lacks end-to-end mutation evidence (F002) | pass with finding |

## Findings

### RSP004-F001 — major — worker publication does not independently bind a dynamic response to the admitted case and group order

- Status: resolved by `2d26a43`.
- Evidence: `service/worker.py` passes only operation, Kernel request SHA and
  optional physical-export hashes into `load_and_validate_response`.
  `service/artifacts.py` checks that experimental `provenance.case_id` equals
  `data.case_id` and that hashes are well formed, but it never compares the
  result with `job.request.payload.case.case_id`, the canonical case input hash,
  or the admitted `current_groups` order.
- Failure mode: a buggy child that copies the expected request SHA can return a
  self-consistent state for a different dynamic topology.  The browser rejects
  it before rendering, but the service can already mark the job succeeded and
  expose its artifact bundle to a direct API client.  This violates the
  service-side publication boundary in the task specification.
- Required action: derive expected case ID, canonical case-input SHA and exact
  current-group order from the stored reconstructed Kernel request; require all
  three at the worker response gate for `forward` and `experimental_exact`.
- Required regression: mutate case ID, input SHA and group order in an otherwise
  internally consistent response and prove publication validation fails.
- Resolution evidence: the worker now supplies the admitted canonical case to
  the response gate; forward and experimental responses are compared against
  its case ID, canonical SHA-256 and ordered current-group IDs.  All three
  mutation attacks fail before job publication.

### RSP004-F002 — major — added independent-filament execution is not proven end to end

- Status: resolved by `2d26a43` and `dc994f5`.
- Evidence: `tests/service/test_target_design.py` validates independent
  reconstruction and existing independent forward presets, while
  `web/tests/unit/targetDesign.test.ts` exercises `addCoil`; the real added-coil
  experimental exact test and both Playwright add/remove solve tests cover only
  the mirrored family.
- Failure mode: an error specific to the independent UI branch, one-filament
  current-group serialization, or nonlinear continuation can escape while the
  milestone claims both topology families work through the real Kernel.
- Required action: add one real asymmetric case with a newly added independent
  filament through forward baseline and zero-delta experimental exact, plus a
  browser test that adds, removes, re-adds, builds the baseline and submits the
  exact job in the independent family.
- Required regression: both paths must assert group identity, filament count,
  response rank/current count and unqualified truth.
- Resolution evidence: a real asymmetric request with an added independent
  filament produces a full-rank `100 x 15` forward response with the submitted
  group last in the explicit ordering.  Its zero-delta experimental operation
  passes the refined independent current invariant and reaches the unchanged
  nonlinear solver, which honestly returns `nonlinear_not_converged` after 400
  iterations with no data or artifact directory.  This is the required real
  execution/failure-atomic evidence for an exploratory path; no tolerance was
  relaxed.  Playwright independently covers remove, re-add, baseline and exact
  submission for the one-filament topology, while the mirrored topology remains
  the proven experimental-success path.

### RSP004-F003 — minor — experimental exact artifact requirement is inconsistent at the Kernel boundary

- Status: resolved by `2d26a43`.
- Evidence correction: the reviewed capability only published
  `experimental_exact.artifacts=true`; the task and service path required an
  artifact bundle, but it omitted an explicit `artifact_output_required` flag.
  `KernelFacade.execute` required a destination only for `exact_geqdsk` and
  exporting forward jobs, and the response schema used optional artifact mode.
- Failure mode: a direct Kernel caller can receive `success=true` with no
  manifest or downloadable experimental evidence, contrary to the published
  operation contract.  The deployed service does supply a directory, so this
  does not corrupt existing live jobs.
- Required action: require a fresh artifact destination for experimental exact,
  make its success schema artifact-required and add a no-destination regression.
- Resolution evidence: capability metadata now explicitly requires output, the
  facade fails without a destination, the response schema requires a nonempty
  descriptor list and manifest hash, and both direct-Kernel behaviors are
  regression-tested.

### RSP004-F004 — major — version upgrade initially rejected valid historical artifacts and duplicated backup sources

- Status: resolved by `203acea` and `c3b4344`.
- Evidence: the pre-deployment live-data audit correctly stopped because
  bundles created by Kernel 1.0.0/1.1.0 were compared only with the current
  1.2.0 manifest version.  The first two backup attempts then stopped because
  multiple job rows referencing the same content-addressed bundle produced the
  same destination twice.
- Failure mode: a scientifically additive release could not prove all existing
  bytes or produce a restorable pre-upgrade backup.  Continuing would have
  violated the data-recovery gate; treating the old data as corrupt would have
  been false.
- Required action: accept only the explicit known Kernel artifact versions,
  bind each stored bundle to its stored result version, and enumerate unique
  content-addressed bundles once per backup.
- Resolution evidence: all 42 live referenced bundles passed integrity under
  Kernel 1.2.0; the final backup contains 661 verified files; a fresh-root
  schema-4 restore and exact solve passed.  Detached artifact/database/backup
  regressions report 47 passes.

### RSP004-F005 — major — a fallback document was immutable-cached at a new production asset path

- Status: resolved by `651b153` and live requalification.
- Evidence: the first web-1.3.0 production validation rejected
  `AuthContext-Cn5clihs.js`: the immutable Pages deployment held the expected
  41,652-byte JavaScript, while the custom domain returned a 1,401-byte SPA
  fallback with `CF-Cache-Status: HIT`.  The available Pages-scoped token could
  not purge the Zone cache and no physical byte was silently accepted.
- Failure mode: the production HTML could reference a poisoned immutable asset
  even though the underlying Pages deployment was correct.
- Required action: rotate to a never-used semantic asset namespace, qualify it
  in preview, publish it, wait until production HTML references that namespace,
  and only then request immutable production assets.
- Resolution evidence: web 1.3.1 uses only `assets/v1.3.1/`; the build policy
  enforces that namespace; all 46 remote assets match bundle
  `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`,
  and four real production browser journeys pass.

### RSP004-F006 — major — browser semantic parity remained pinned to Kernel 1.0.0

- Status: resolved by `474e32d`.
- Evidence: after all product tests passed, regenerating the parity corpus
  failed because `generate_browser_parity_corpus.py` hard-coded
  `kernel_v1`/`1.0.0`.  After selecting the current 1.2.0 golden corpus, the
  JavaScript projection still omitted the additive forward
  `response_baseline` field.
- Failure mode: a future acceptance could either fail for the wrong version or
  avoid running fresh cross-language parity, allowing Python/TypeScript
  contract drift to escape an intended independent gate.
- Required action: derive the golden namespace and manifest identity from the
  authoritative Kernel version, cover that binding in a workflow regression,
  and keep the JavaScript projection complete for the current forward golden.
- Resolution evidence: the generator creates a Kernel-1.2.0 corpus; JavaScript
  validates all eight responses and 887 semantic leaves; two focused tests pass
  in both the main and a detached `474e32d` worktree.

## Baseline audit

- No change to COCOS 3, signs, normalization, `2*pi`, QPSI or SI conversion was
  found.
- The production GEQDSK path remains reachable only through qualified exact.
- No browser scientific implementation was introduced.
- No M15, PWSO, registration, TypeScript Kernel or WebAssembly work was started.

## Final re-review verdict

The original reviewed ref failed pending repair.  All six findings now have
committed executable or operational repairs.  A clean detached worktree at
`651b153` passed 47 focused artifact/database/backup regressions; the complete
repository reports 642 passes with one inherited optional FreeGS skip; local
Chromium reports 58 passes; and the exact production bundle/API/browser gates
pass.  There is no open Critical or Major finding.  Verdict:
**PASS_WITH_LIMITATIONS** for the explicit experimental and single-host limits
listed in the acceptance report.
