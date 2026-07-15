# OFL-KERNEL-001 — transport-neutral Python Kernel facade and v1 contracts

## Goal

Provide one stable Python entry point over the already accepted scientific
modules.  A caller can validate and execute forward, exact-state preview,
qualified exact and exact-GEQDSK requests without knowing internal module layout,
while every result remains truth-labelled, content-addressed and independent of
HTTP, a database, containers or browser code.

## Context and baseline

- Base: `single-python-kernel-architecture-accepted` / `d303665`.
- Exact domain certificate:
  `de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e`.
- Exact anchor:
  `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
- Canonical Stage-2.5 gfile:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- M7 workload: lazy preparation is seconds; prepared preview is about 0.097 s;
  a nonzero exact continuation is about 110 s; GEQDSK build is about 5.7 s.

## Scope

In scope:

- `solver.kernel` with no outward adapter imports;
- contract version `1.0.0`, Kernel version, negotiation and explicit migration
  registry;
- strict JSON request parser and canonical request identity;
- operations `capabilities`, `forward`, `preview`, `exact`, `exact_geqdsk`;
- lazy trusted-resource backend constructed from repository configuration, never
  request-supplied paths;
- response truth/provenance/diagnostic/data/artifact envelope;
- optional atomic artifact output to a fresh caller-supplied path outside the
  transport request;
- deterministic JSON Schema and TypeScript transport declarations;
- success/failure/version/non-square golden corpus and CLI;
- unit, integration, mutation and clean-import tests.

Out of scope:

- HTTP, authentication, sessions, CSRF/CORS, jobs, SQLite, child-process
  supervision, Docker, Tunnel/DNS and external deployment;
- UI design or browser code;
- additional current range, models, equations, profiles, normalization or
  scientific optimization;
- asynchronous behavior—the M9 worker owns process deadlines and job state.

## V1 request contract

Common exact fields, with `additionalProperties=false`:

```json
{
  "contract_version": "1.0.0",
  "request_id": "client-visible opaque ID, 1-64 safe characters",
  "operation": "capabilities|forward|preview|exact|exact_geqdsk",
  "payload": {}
}
```

Canonical `request_sha256` hashes compact sorted JSON containing exactly
`contract_version`, `operation` and `payload`; `request_id` is transport
correlation and is excluded.  Duplicate JSON keys and NaN/Infinity are rejected
before this identity exists.

Operation payloads:

- `capabilities`: empty object;
- `forward`: one complete existing Stage-2 case object, under `case`;
- `preview`: exact `domain_certificate_id`, `exact_anchor_id`, all seven signed
  `delta_currents_hat` group keys, and boolean `include_response_jacobian`;
- `exact`: same identity/current fields without a Jacobian flag;
- `exact_geqdsk`: exact fields plus complete explicit accepted `physical_config`.

Requests contain no repository, anchor, certificate, evidence, output or secret
path.  The facade constructor owns trusted resources.  Unknown fields fail;
major/minor/patch versions not implemented by the migration registry fail
instead of being guessed.

## V1 result contract

Every response contains:

- exact request ID/hash, contract and Kernel versions, operation and model;
- `success`, stable `status`, warnings and errors;
- truth: `is_equilibrium`, `geqdsk_export_allowed`, qualification status;
- conventions: COCOS, flux/field/current signs, normalization, `2*pi`, internal
  `(Z,R)` and GEQDSK order;
- provenance: input/certificate/anchor/state/config IDs as applicable;
- bounded summary/data fields and immutable artifact descriptors;
- elapsed time for diagnostics, excluded from semantic goldens.

Successful truth matrix:

| Operation | Equilibrium | GEQDSK allowed | Model |
|---|---:|---:|---|
| capabilities | false | false | `openfusionlab_kernel` |
| forward | true | false | `solovev_fixed_boundary_green_pf` |
| preview | false | false | `frozen_source_preview` |
| exact | true | true | `solovev_free_boundary_fixed_ip_paxis` |
| exact_geqdsk | true | true | `solovev_free_boundary_fixed_ip_paxis` |

A successful client-supplied forward case is a numerically validated reference
equilibrium only.  It is labelled `numerically_validated_forward_only` and is
not authorized for production GEQDSK because its case, grid and validation
controls are not the certificate-bound exact path.  This clarification resolves
adversarial finding F004; it changes no equation, tolerance or numerical value.

Any failure forces both truth booleans false, empty scientific data and no
artifact descriptors.  The underlying named error is preserved under a stable
contract status; a previous success is never reused.

## Artifact contract

Artifact output is an out-of-band Python/CLI argument.  It must be absent and
have an existing parent.  The Kernel writes a sibling temporary directory,
checks every regular file, forbids symlinks/traversal, records relative path,
media type, size and SHA-256, writes a canonical manifest, fsyncs, then renames.
It refuses overwrite.  Failed operations publish nothing.

The v1 array contract uses compressed NPZ with explicit `R_hat`, `Z_hat` and
named `(NZ,NR)` arrays; CSV curves use ordered `R_hat,Z_hat`.  GEQDSK retains
its strict writer plus evidence sidecars and R-fastest disk ordering.

## Physics/numerical contract

- No equations are added.  The facade calls the accepted Python functions.
- COCOS 3, `psi=R A_phi=Phi_p/(2*pi)`, `BR=-psi_Z/R`, `BZ=psi_R/R`, no extra
  `2*pi`.
- `-p'=a`, `-FF'=b`, `Jphi=-aR-b/R`; currents and fields remain signed.
- Dimensionless and SI transformations remain centralized in existing modules.
- Exact requests must match both certificate and anchor IDs and be inside the
  certificate with no clipping.
- Preview always uses the exact-state anchor but freezes its plasma source.
- Exact GEQDSK must bind the persisted M6 report and two-reader external
  validation; a successful exact state alone cannot bypass that evidence.

Independent validation A: execute accepted modules directly and through the
facade on identical inputs, then compare physics summaries, state IDs and at
least ten asymmetric coordinates on an `NR != NZ` field.

Independent validation B: regenerate contracts/goldens, independently recompute
canonical hashes and mutate axes, signs, truth, versions, certificate IDs,
failure payloads and artifact bytes; each realistic defect must be detected.

## Design contract

Not applicable.  No user interface is produced.  TypeScript output is a
generated data declaration for a future thin client, not a designed component
or scientific implementation.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| facade subtly changes science | false browser/API truth | direct-module equality and no science-module edits |
| stale result on failure | wrong equilibrium/download | immutable response constructor and failure mutations |
| request carries server path | traversal/evidence bypass | schemas/runtime forbid path fields; resources out of band |
| schema differs from runtime | client accepts invalid data | deterministic generator plus positive/negative corpus |
| contract hash is unstable | duplicate jobs/cache errors | canonical independent SHA-256 tests |
| array transpose | misleading plot/GEQDSK | non-square grid and ten-coordinate checks |
| generated TS becomes second Kernel | duplicated physics | declarations only; scan for equations/scientific functions |
| lazy facade imports heavy service stack | poor reuse/architecture drift | blocked-import clean subprocess and AST dependency test |

## Capabilities considered

| Capability | Decision | Reason |
|---|---|---|
| `$openfusionlab-delivery` | used | required high-risk gated workflow |
| stdlib contract/generator | used | minimal deterministic runtime surface |
| Pydantic/FastAPI/jsonschema | skipped | unnecessary runtime/service dependencies in Kernel |
| Node/TypeScript compiler | skipped | declarations only; browser milestone owns toolchain |
| Figma/Opendesign/imagegen | skipped | no visual artifact in M8 |

## Done when

- [ ] clean `import solver.kernel` and capabilities call load no banned adapter;
- [ ] five actual operations have strict request/result behavior;
- [ ] direct/facade scientific values and non-square arrays agree;
- [ ] all named failures are diagnostics-only and cannot publish artifacts;
- [ ] schema/TS/goldens regenerate byte-for-byte;
- [ ] request/artifact hashes and overwrite/traversal/tamper guards pass;
- [ ] CLI uses strict JSON and correct exit codes;
- [ ] detached review has zero open Critical/Major;
- [ ] full tests, source checksum and canonical gfile hash pass.

## Decisions needed

None.  Physical and deployment choices were frozen by M6/M7 and ADR-002.
