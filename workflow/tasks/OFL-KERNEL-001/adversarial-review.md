# OFL-KERNEL-001 — detached adversarial review

## Review identity

- Mode: detached read-only worktree
- Base: `d3036652e899f5a4c696bdc76090d8b22bc3f9ac`
- Reviewed implementation: `50b34e83d44a658a48e76533fbb084b40ecd9dcc`
- Reviewer role: contract, scientific-truth, artifact and service-boundary
  adversary
- Review tree: clean before and after all probes; no implementation edit was
  made during this pass

## Verdict

**CHANGES_REQUIRED** — six Major and two Minor findings are open.  The facade
correctly delegates accepted science, keeps capabilities lightweight, preserves
rectangular array order and evidence-binds exact GEQDSK, but its object
immutability and machine-contract guarantees can be bypassed after validation.
The false forward qualification and expensive pre-identity preparation would
also become unsafe service behavior in M9.

## Attack coverage

- Reconstructed the request hash, operation truth matrix and artifact protocol
  from the specification without relying on implementation comments.
- Mutated request/response nested objects after frozen dataclass construction.
- Compared runtime parsing against generated JSON Schema for numeric strings,
  booleans and physical configuration values.
- Validated contradictory failure documents against the generated response
  schema and inspected transport declarations for operation-specific types.
- Audited arbitrary forward-case trust and user-controlled numerical failure
  thresholds against unconditional qualification labels.
- Traced certificate/anchor mismatch ordering relative to expensive scientific
  preparation.
- Attacked artifact output with symlink parents and inspected manifest/hash
  correlation invariants.
- Checked CLI options and exit-code documentation against code.
- Rechecked clean imports/AST dependencies, direct science adapter paths,
  GEQDSK evidence validation, non-square sampling and the focused test suite.

## Findings

### OFL-KERNEL-001-F001 — Major — shallow immutability breaks frozen truth and identity

Evidence:

```text
before convention -(1/R)*dpsi/dZ
after convention MUTATED
failed before {} {is_equilibrium: false, ...}
failed after {stale: {equilibrium: true}} {is_equilibrium: true, ...}
request hash 5928...; current before 0.0; same hash; current after 123.0
```

`MappingProxyType` protects only the outer convention/request mapping, and a
frozen dataclass does not freeze nested dictionaries/lists.  A caller can
mutate signed conventions globally, change a parsed payload without changing
its SHA-256, or add stale equilibrium data and true truth flags to a validated
failure response.

Required action: recursively freeze request/response/convention JSON values,
validate exact truth fields and artifact correlation after freezing, return
plain copies only from serialization, and regress all three mutations.

### OFL-KERNEL-001-F002 — Major — runtime accepts schema-invalid numerical types

`KernelRequest.from_mapping` accepted all of:

- string `geometry.matching_eta`;
- string and boolean current deltas;
- string `reference_major_radius_m`.

The committed JSON Schema rejected all four.  Existing scientific parsers may
silently coerce these values (`false` can become zero), so the canonical hash
can describe a different JSON type than the numerical operation actually uses.

Required action: share explicit finite-number/integer/string/array validation
across every case, current and physical-config field; exclude booleans from
numbers/integers; add runtime/schema parity mutations.

### OFL-KERNEL-001-F003 — Major — response machine contract is not strict

The generated response schema declares `conventions`, `provenance` and `data`
as arbitrary objects.  It successfully validated a document with
`success=false`, `truth.is_equilibrium=true` and a stale flux payload.  It also
cannot detect a missing/renamed operation-specific field, changed COCOS block,
artifact/manifest mismatch or success carrying errors.  The TypeScript response
uses only `JsonObject`, so it is not a discriminated product contract.

Required action: generate an operation/success-discriminated response schema,
freeze conventions as an exact constant, type operation data structures,
encode failure and artifact invariants, and emit corresponding transport-only
TypeScript data/response unions.  Test realistic invalid documents without
depending on the project reader.

### OFL-KERNEL-001-F004 — Major — arbitrary forward input receives false production qualification

Every numerically successful client-supplied forward case unconditionally
returns `qualification_status=stage_2_5_qualified` and
`geqdsk_export_allowed=true`.  The payload includes user-controlled grid,
regularization and failure thresholds, and may describe a new shape never
covered by the frozen Stage-2.5/third-party GEQDSK evidence.  This can turn a
custom or deliberately weakened numerical configuration into a falsely
qualified result.

Required action: keep a successful forward result labelled as an equilibrium,
but mark the generic/custom forward path as not GEQDSK-authorized and not
Stage-2.5 production-qualified.  Exact GEQDSK remains the evidence-bound export
path.  Update the task specification, docs, truth goldens and regression tests;
do not change any equation or tolerance.

### OFL-KERNEL-001-F005 — Major — CLI contract and automation exit semantics diverge

The normative documentation uses `--artifacts`, while the parser only accepts
`--output`.  It promises exit 2 for invalid invocation and exit 1 for a valid
scientific/operational failure, but the implementation returns exit 2 for every
failure.  Job automation therefore cannot distinguish malformed requests from
non-convergence or artifact failure.

Required action: accept the documented artifact flag (retain an alias if
useful), define request-error versus execution-failure status sets, return the
documented codes and add subprocess regressions.

### OFL-KERNEL-001-F006 — Major — bad certificate/anchor pays the full preparation cost

`_check_identity` calls `_prepare` before comparing the two public SHA-256
identities.  A fresh process therefore solves the forward anchor and builds
response engines before rejecting an obviously wrong certificate, turning
cheap invalid input into tens of seconds of CPU work.

Required action: load and validate the small domain certificate first, compare
both IDs against it, and only then prepare numerical state.  Prove with an
injected preparation bomb that mismatches do not call preparation.

### OFL-KERNEL-001-F007 — Minor — artifact destination accepts symlink parents

An output under a symlinked parent was accepted and installed in the resolved
target (`ACCEPTED_SYMLINK_PARENT True`), despite the stated real-parent/no
traversal contract.  Artifact contents themselves were correctly protected.

Required action: require a canonical existing parent and reject `.`/`..` or any
resolved-parent mismatch before creating the temporary directory.

### OFL-KERNEL-001-F008 — Minor — manifest correlation is under-specified

The response constructor permits a manifest hash without artifacts, and the
manifest verifier/schema permit an empty manifest.  The normal publisher never
emits these states, but an imported/cached response can pass structural checks.

Required action: enforce a nonempty descriptor list for manifests and exact
`bool(artifacts) == bool(manifest_sha256)` correlation in runtime and schema.

### OFL-KERNEL-001-F009 — Major — optional Jacobian cannot be serialized

This was discovered by the fix-time focused re-review when the previously
untested `include_response_jacobian=true` branch was added to the strict schema
test.  Unsupported analytic derivatives use NaN internally together with an
`analytic_mask=false` marker, so the original generic JSON conversion rejected
an otherwise successful Jacobian response as non-finite.

Required action: serialize only these explicitly masked unavailable analytic
entries as JSON `null`, preserve finite-difference values, encode
`number|null` in schema/types and continue rejecting every other NaN/Infinity.

## Checks that passed

- Clean import and dependency AST scan found no service/database/container
  imports and no eager scientific import.
- Accepted science is called directly; no second equation implementation was
  found.
- Exact GEQDSK evidence validation binds persisted domain, report SHA,
  qualification commit, local/production certificate IDs and COCOS 3.
- Artifact file tamper, unmanifested file, child symlink, traversal descriptor,
  overwrite and pre-publication verification failure tests passed.
- Focused detached suite: 11 passed; implementation diff whitespace check
  passed; detached tree remained clean.

## Fix gate

All F001–F006 and F009 regressions are required before the fix gate.  F007–F008 are
small and should be resolved in the same repair because they define the M9
storage boundary.  Re-review must validate generated artifacts byte-for-byte,
re-run live Kernel goldens, source checksums and the frozen gfile hash.
