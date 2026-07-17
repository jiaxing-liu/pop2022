# OpenFusionLab Python Kernel contract v1

## Status and boundary

`solver.kernel` is the sole supported product-facing entry point to the accepted
Python scientific implementation. Contract version `1.0.0` and Kernel version
`1.1.0` expose transport-neutral synchronous calls; HTTP, authentication,
database state, queues, cancellation, deadlines, containers and browser code
remain outside this package.

The facade does not implement another solver.  It delegates to the accepted
`solver.reference`, `solver.response`, `solver.free_boundary` and
`solver.geqdsk` modules.  A browser or service must not reproduce these
equations.  M9 will call this interface from an isolated child job process.

The public import is:

```python
from solver.kernel import KernelFacade, loads_strict

facade = KernelFacade(repository="/trusted/repository/root")
response = facade.execute(loads_strict(request_bytes))
document = response.to_mapping()
```

The facade instance owns a prepared scientific anchor and is intentionally not
declared thread-safe.  A worker process must serialize calls through one facade
or give each child process its own instance.  This matches the accepted
single-worker deployment and prevents shared mutable numerical state.

## Request envelope and identity

Every request has exactly four fields:

```json
{
  "contract_version": "1.0.0",
  "request_id": "client-correlation-id",
  "operation": "capabilities",
  "payload": {}
}
```

- Unknown or missing fields fail.
- `request_id` is 1–64 characters from `A-Z`, `a-z`, `0-9`, `_`, `.`, `:`, `-`.
- `loads_strict` rejects duplicate keys, invalid UTF-8, NaN and Infinity.
- In-memory calls also reject non-finite or non-JSON values.
- A request cannot contain repository, evidence, output or secret paths.

`request_sha256` is SHA-256 of compact, key-sorted UTF-8 JSON containing exactly
`contract_version`, `operation` and `payload`.  It deliberately excludes
`request_id`, so transport retries have the same scientific identity.

There is no implicit version coercion.  `solver.kernel.migrations` contains the
reviewed migration registry; it is empty for v1 and rejects every older or
newer version.  Clients should call `capabilities` before using an unfamiliar
Kernel version.

## Operations

| Operation | Payload | Equilibrium truth | Artifact behavior |
|---|---|---:|---|
| `capabilities` | empty | no | none |
| `forward` | Stage-2 `case`; optional compact `physical_export` or legacy complete `physical_config` | yes, reference-only | Stage-2 bundle; experimental GEQDSK requires a fresh artifact directory |
| `preview` | certificate, anchor, all signed current deltas, Jacobian flag | no | optional preview bundle |
| `exact` | certificate, anchor, all signed current deltas | yes | optional exact-state bundle |
| `exact_geqdsk` | exact payload plus complete physical configuration | yes | required evidence-bound bundle |

The forward case excludes the source file's documentation-only `validation`
block. All scientific fields are retained; reference artifact paths are not a
product input. Forward accepts at most one of two explicitly different export
inputs:

- `physical_config` is the legacy, complete Stage-2.5 physical configuration;
- `physical_export` is compact product input version `1.0.0`. It offers either
  `(R0, B_ref)` or `(R0, signed target Ip)`, plus explicit pressure reference,
  normalized GEQDSK grid and optional user limiter. Target-current mode derives
  `B_ref = mu0 Ip_target / (R0 Ip_hat)` and never overrides computed `CURRENT`.

The compact input is resolved inside the Python Kernel against the frozen
physical template. The response carries both compact-request and resolved-
configuration SHA-256 identities, submitted/derived/calculated SI quantities,
unit scales, profiles, PF currents in amperes, and complete GEQDSK validation.
Both paths invoke the same generic Stage-2.5 builder and may produce
`experimental_geqdsk/gfile`, its metadata and component NPZ. Build, profile,
current, q, project-reader round-trip and independent fixed-width checks must
pass before those files are published. The forward truth flags do not change
and metadata remains `production_ready=false`. A forward request containing
either export input fails with `artifact_output_required` before scientific
execution when the caller does not supply a fresh out-of-band artifact
directory; it cannot report export success with an empty artifact set.

Matching point count and `eta` remain ordinary fields of the complete forward
case. The accepted PF solver chooses a square direct solve when independent
rows equal coil unknowns and SVD least squares when rows exceed unknowns.
Mirrored full-surface cases publish a minimum of twice the shared current-group
count because `M=N_groups` was independently reproduced as rank deficient.
More matching points improve surface sampling but do not repair linearly dependent response columns;
rank, condition number, singular values, fit residual and dense hold-out error
remain mandatory diagnostics rather than hidden success criteria.

`preview` uses the exact-state anchor and a frozen plasma source.  Its field,
critical-point and boundary response is useful for interaction, but it is never
labelled an equilibrium and can never authorize GEQDSK.
When a response Jacobian is requested, an unsupported analytic derivative is
represented by `null` exactly where `analytic_mask` is false; finite-difference
values remain numerical. The browser exposes both matrices, Richardson error,
the mask, steps, per-group trust radii, validation maxima and warning/error
vectors; its CSV is a presentation-only flattening of the same Kernel data.
NaN/Infinity anywhere else fails the response.

`exact` and `exact_geqdsk` require the exact active certificate and anchor IDs,
all seven current-group keys and a point inside the qualified current domain.
There is no clipping or fallback to a previous state.  `exact_geqdsk` also
requires the accepted qualification report and two-reader external validation
from trusted repository resources.  A client-supplied forward case is labelled
`numerically_validated_forward_only` with `geqdsk_export_allowed=false`; its
case and numerical controls are not certificate-bound.  Only `exact_geqdsk` is
the v1 evidence-bound production gfile operation. A generic forward gfile is an
explicitly scaled research artifact, not an alternative route to production
qualification.

Canonical request examples live in [reference/inputs/kernel_v1](../reference/inputs/kernel_v1).
The machine schema is
[kernel-request.schema.json](../reference/contracts/kernel/v1/kernel-request.schema.json).

## Response truth contract

Every response contains the request and version identities, operation/model,
success/status, truth flags, conventions, provenance, bounded scientific data,
artifact descriptors, elapsed time, warnings and errors.

Successful truth is fixed as follows:

| Operation | `is_equilibrium` | `geqdsk_export_allowed` | Qualification |
|---|---:|---:|---|
| capabilities | false | false | `not_applicable` |
| forward | true | false | `numerically_validated_forward_only` |
| preview | false | false | `non_equilibrium_preview` |
| exact | true | true | certificate result |
| exact_geqdsk | true | true | certificate result plus GEQDSK evidence |

Every failure forcibly has:

```json
{
  "success": false,
  "truth": {
    "is_equilibrium": false,
    "geqdsk_export_allowed": false,
    "qualification_status": "failed"
  },
  "data": {},
  "artifacts": [],
  "artifact_manifest_sha256": null
}
```

Thus a topology change, non-convergence, certificate mismatch, invalid request
or artifact error cannot reuse an earlier successful field or download.  Host
paths and raw unexpected exception messages are not exposed.

## Frozen conventions

Every response carries the same explicit convention block:

- COCOS 3 in right-handed cylindrical `(R,phi,Z)` coordinates;
- `psi = R A_phi = Phi_p/(2*pi)`;
- `B_R = -(1/R) dpsi/dZ`, `B_Z = +(1/R) dpsi/dR`;
- `pprime_hat=-a_hat`, `ffprime_hat=-b_hat` and
  `Jphi_hat=-a_hat R_hat-b_hat/R_hat`;
- no additional `2*pi` factor; physical flux is Wb/rad;
- `R_hat=R/R0`, `Z_hat=Z/R0`, `psi_hat=psi/(R0^2 B0)` and
  `I_hat=mu0 I/(R0 B0)`;
- internal two-dimensional arrays are `(Z,R)=(NZ,NR)`; GEQDSK serializes R
  fastest.

The facade does not reinterpret current, `F`, `q`, `Ip`, `B0` or flux signs.

## Artifact publication

The optional artifact directory is a Python/CLI argument, never a request
field.  Its parent must already exist and the destination must not.  The Kernel:

1. creates a sibling temporary directory;
2. rejects symlinks, non-regular files and unsafe relative paths;
3. hashes every file and writes `manifest.json`;
4. fsyncs and verifies the complete temporary bundle;
5. atomically renames it into place without overwrite.

Any production or verification error removes the Kernel-created temporary
output and returns diagnostics only.  Each descriptor records relative path,
media type, byte count and SHA-256.  Consumers must verify the manifest before
serving or importing artifacts.  Compressed grids retain explicit `R_hat`,
`Z_hat` and named `(NZ,NR)` arrays; curve CSV files retain ordered `R_hat,Z_hat`.

## Generated contracts and golden corpus

Regenerate or check declarations:

```bash
python scripts/generate_kernel_contracts.py
python scripts/generate_kernel_contracts.py --check
```

Regenerate or byte-check real scientific goldens:

```bash
python scripts/generate_kernel_goldens.py
python scripts/generate_kernel_goldens.py --check
```

The active Kernel 1.1.0 corpus is
`reference/expected_outputs/kernel_v1_1_0/`. The previously accepted Kernel
1.0.0 corpus remains byte-frozen in `reference/expected_outputs/kernel_v1/`;
implementation releases create a new versioned corpus rather than editing an
accepted one. Both corpora use contract version 1.0.0.

The golden projection excludes elapsed time and artifact-directory metadata but
freezes request identity, truth, conventions, provenance, diagnostics,
critical points, curve samples and ten asymmetric samples from non-square
fields.  Named failure goldens cover unsupported version, certificate mismatch
and outside-domain current.  Runtime tests compare floating values at
`rtol=5e-12`, `atol=5e-14`; the generator check is byte exact in the accepted
environment.

## CLI

```bash
python -m solver.kernel.cli capabilities
python -m solver.kernel.cli execute \
  --request reference/inputs/kernel_v1/exact-zero.request.json
python -m solver.kernel.cli execute \
  --request reference/inputs/kernel_v1/exact-geqdsk-zero.request.json \
  --artifacts output/kernel-exact-geqdsk
```

Standard output is the response JSON.  Invalid input uses exit code 2; a valid
request with a failed scientific result uses exit code 1.  M9 may add HTTP and
job-state mappings, but it must preserve this contract and must not move service
concerns into the Kernel.
