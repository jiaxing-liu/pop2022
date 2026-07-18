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

## Baseline audit

- No change to COCOS 3, signs, normalization, `2*pi`, QPSI or SI conversion was
  found.
- The production GEQDSK path remains reachable only through qualified exact.
- No browser scientific implementation was introduced.
- No M15, PWSO, registration, TypeScript Kernel or WebAssembly work was started.

## Review verdict

The original reviewed ref failed pending repair.  All three findings now have
committed executable repairs.  Final acceptance remains blocked until a fresh
detached re-review reproduces the attacks against the fix ref and the full
acceptance suite passes.
