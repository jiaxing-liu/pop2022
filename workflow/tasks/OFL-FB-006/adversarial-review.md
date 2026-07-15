# OFL-FB-006 — adversarial review

## Review identity

- Reviewer/context: Codex role-separated review in `/tmp/openfusionlab-m7-review`
- Mode: detached
- Base ref: `m6-local-domain-geqdsk-accepted` (`fa67def`)
- Reviewed ref: `f6f6d4a4e2e294ac3f0a1f101ce438b324a84547`
- Review is read-only: yes
- Known independence limitation: an external `codex review` process was attempted
  from the detached tree but network execution was rejected because it would
  transmit private repository content.  No bypass was attempted.  The same
  execution identity therefore performed a role-separated, immutable-tree
  review backed by executable mutations rather than an external model opinion.

## Claim reconstructed from specification

The reviewed diff must expose one strict M6-certificate-bound exact response,
one explicitly non-equilibrium exact-state preview, selected reproducible
four-endpoint `h`/`h/2` derivatives, the preview/exact difference at identical
currents, and a workload record that measures the actual product paths including
exact GEQDSK.  Invalid or numerically unqualified data must not acquire success,
equilibrium or export claims.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Scope/diff audit | Read complete `fa67def..f6f6d4a` diff in detached worktree | 16 changed files, 2897 added lines, `git diff --check` clean | pass with findings below |
| Product preview workload identity | Trace benchmark construction | benchmark imports/calls `anchor_from_forward`, not `exact_preview_anchor` | M7-F001 |
| Required export timing | Search benchmark for free-boundary GEQDSK builder/writer | no GEQDSK call or measurement exists | M7-F001 |
| Preview/exact model boundary | `rg -n "model_form_difference|model.form" solver scripts tests reference/expected_outputs` | only specification prose; zero-delta preview test is the sole comparison | M7-F002 |
| Tampered derivative provenance | Halve both derivative matrices in a temporary PF4 JSON, then invoke `--reclassify-existing` | command returned `success=true`, unchanged endpoint IDs and scaled discrepancy | M7-F003 |
| Forged success table | Construct `ExactResponseTable` with bogus status/certificate/anchor and self-consistent dummy arrays | printed `True bogus-success not-a-certificate not-an-anchor` | M7-F003 |
| Content-ID mutation | Replace exact preview anchor baseline currents by `+1e-6` while retaining immutable shape | construction succeeded and printed same anchor ID | M7-F004 |
| Large h/h2 inconsistency | Trace `centered_response` and table invariants | any finite classified matrix returns `qualified_exact_response`; only frozen artifact test has a 5% ceiling | M7-F005 |
| Frozen source/gfile integrity | checksum and canonical gfile command from implementation evidence | original manifest passes; gfile hash unchanged | pass |

## Findings

### M7-F001 — major — workload evidence does not measure the accepted product preview or exact GEQDSK

- Status: open
- Evidence: `scripts/benchmark_m7_compute_budget.py:34,72-80` constructs
  `anchor_from_forward(forward)`, whereas M7 adds the exact-state anchor in
  `solver/response/exact_anchor.py`.  The benchmark has no call to
  `build_free_boundary_geqdsk` or `write_free_boundary_geqdsk_outputs`, although
  task-spec scope item 6 requires an exact GEQDSK measurement.  It also records
  Python but not required dependency versions.
- Violated requirement and impact: the deployment gate may use latency/memory
  numbers from a different preview source and omits a required production
  operation, so the documented capacity decision is not evidence-complete.
- Required correction: build the preview from the solved exact anchor, time a
  bound exact GEQDSK build/write in a temporary destination, record package
  versions and product identities, regenerate the budget and strengthen its test.
- Required regression: fail if preview anchor kind/state differs from the exact
  anchor, GEQDSK timing is absent/failed, or required versions are absent.

### M7-F002 — major — required preview/exact model-form comparison is absent

- Status: open
- Evidence: the implementation contains no `model_form_difference` field or
  nonzero identical-current comparison.  `test_exact_preview_anchor.py` checks
  only zero current.  Repository search finds the term only in specifications.
- Violated requirement and impact: scope item 4 and the done condition are not
  implemented.  The product cannot quantify or truthfully display the difference
  between frozen-source preview and re-equilibrated exact output.
- Required correction: for every frozen response endpoint, evaluate the exact-
  anchor preview at the identical current delta; store exact values, preview
  values and `preview-minus-exact` under the literal name
  `model_form_difference`, with immutable truth/export labels.
- Required regression: reconstruct every difference from stored endpoint
  observables, verify zero identity separately, and reject a preview failure or
  current mismatch without publishing exact-response success.

### M7-F003 — major — response success and provenance can be forged from self-consistent numbers

- Status: open
- Evidence: `reclassify_existing` verifies only anchor/certificate/name identity,
  then trusts derivative arrays.  A temporary artifact with both derivative
  matrices halved was accepted as successful.  The frozen artifact test checks
  algebraic self-consistency but cannot derive the matrices from endpoint values.
  Separately, direct construction accepted a successful table with
  `status=bogus-success`, non-hash IDs and unrelated arrays.
- Violated requirement and impact: a stale or altered response can retain valid
  endpoint IDs and a qualified status; deterministic replay and strict
  transport-neutral result invariants are therefore unproven.
- Required correction: remove the trust-only reclassification path; include all
  four exact endpoint observable vectors; derive response matrices from them;
  validate status, IDs, matrix relationships and certificate identity; perform a
  full endpoint replay against the current stored files and bind its hashes.
- Required regression: derivative or endpoint-observable mutation, bogus status,
  malformed IDs and replay mismatch must fail.

### M7-F004 — major — the exact preview anchor's claimed content ID omits mutable scientific content

- Status: open
- Evidence: `_identity` hashes the state ID, coils and input hash but not the
  anchor's baseline currents, flux arrays, grid, seeds, LCFS or domain
  certificate.  `dataclasses.replace(anchor,
  baseline_currents_hat=readonly(anchor.baseline_currents_hat+1e-6))` succeeded
  with the same `anchor_id`.
- Violated requirement and impact: a preview can carry changed currents or fields
  under an unchanged content identity, defeating cache/provenance guarantees and
  permitting wrong current labels.
- Required correction: hash every scientific array and scalar used by preview,
  including certificate/case identity, and validate geometric shapes, seed
  finiteness and limiting index.
- Required regression: mutations of currents, each field/grid, LCFS, certificate,
  seeds and coil configuration must change the expected ID or be rejected.

### M7-F005 — major — arbitrary h/h2 disagreement can still report qualified success

- Status: open
- Evidence: after classification `centered_response` unconditionally constructs
  `success=true,status=qualified_exact_response`.  `ExactResponseTable` does not
  enforce a consistency ceiling or even recompute scaled/absolute matrices.  The
  `<0.05` check exists only for three frozen JSON files.
- Violated requirement and impact: a new group/radius with unstable step-halving
  can be presented as a qualified derivative despite failing the stated
  numerical qualification purpose.
- Required correction: freeze the response-consistency ceiling in the
  specification and production module; reject publication when either material
  relative disagreement or insignificant-effect floor fraction exceeds it;
  recompute table relationships in `__post_init__`.
- Required regression: a synthetic finite but inconsistent h/h2 pair must return
  diagnostics-only failure, while all three frozen columns remain below the
  frozen ceiling.

## Scope and baseline audit

- Next milestone was not started: yes; no API, UI or deployment code appears.
- Frozen conventions/artifacts remain unchanged: original checksums and canonical
  gfile passed; no sign, COCOS or `2*pi` change was found.
- Dependency/provenance review: no dependency change.  External Codex review was
  unavailable for the disclosed private-data/network reason.

## Review verdict

FAIL. Five Major findings remain open.  M7 cannot be accepted and the
single-kernel architecture milestone cannot begin until all five are fixed,
regression-tested and re-reviewed from committed evidence.

---

## Detached repair re-review

Re-review target: `973ddf02fa2df235ead6c48a311e3b968d25be45` in clean detached
worktree `/tmp/openfusionlab-m7-rereview`.  The builder worktree was not used to
edit or reinterpret the reviewed files.

| Original attack | Re-review evidence | Result |
|---|---|---|
| M7-F001 forward-preview/missing-GEQDSK workload | Budget requires `free_boundary_exact_anchor`, exact-state ID/certificate, non-equilibrium flags, dependency versions, and successful exact GEQDSK build/write bound to the endpoint | resolved |
| M7-F002 absent nonzero model-form comparison | All 12 nonzero endpoints store exact/preview values at identical currents and literal `model_form_difference=preview-exact`; each artifact has a nonzero maximum | resolved |
| M7-F003 halved derivatives and forged success | Direct proportional tamper raises `full replay disagrees`; endpoint values independently reconstruct both matrices bit-for-bit; bogus status/non-hash metadata regression rejects construction | resolved |
| M7-F004 unchanged content ID after current mutation | Current, LCFS, certificate and input mutations retaining the old ID raise content-identity failure; implementation hash covers every preview scientific input | resolved |
| M7-F005 unbounded finite h/h2 success | Synthetic material inconsistency raises `failed_validation:response_consistency`; all frozen columns remain strictly below 0.05 | resolved |

Detached targeted command result: `10 passed in 42.90 s`.  An additional
read-only reconstruction script reports all three endpoint reconstructions,
nonzero model-form evidence, proportional-tamper rejection and exact-preview /
GEQDSK workload evidence as PASS.  The detached tracked tree remained clean.

The repository's raw POP archive and canonical output directory are intentionally
untracked and therefore absent from a detached Git worktree; a checksum command
there correctly reports missing paths and is not used as integrity evidence.
The same checksum manifest passed in the owner working directory before and
after repair, and the canonical gfile remained
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

External Codex-as-a-service review remained unavailable because sending private
repository content to an external service was not explicitly authorized.  The
accepted review mode is therefore the disclosed local detached, role-separated
review; no external-review claim is made.

## Repair re-review verdict

PASS.  M7-F001 through M7-F005 are resolved.  No Critical/Major issue remains,
and the task may proceed to complete-suite validation and acceptance.
