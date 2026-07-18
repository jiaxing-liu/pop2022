# OpenFusionLab Solov'ev equilibrium reference solver

This repository contains the completed Stage 1, Stage 2, and Stage 2.5 scientific
reference implementation:

```text
target Solov'ev shape
-> analytic coefficients
-> LCFS and matching surface
-> plasma Green integral and PF-current match
-> total R-Z flux
-> physical profiles, CURRENT, QPSI, and GEQDSK
```

It runs without Mathematica or MATLAB. M4 also contains a changed-PF-current
**frozen-source preview**: it superposes PF vacuum fields and tracks local
topology, but is explicitly not a new equilibrium. M5 now contains the separate
self-consistent fixed-`I_p`/fixed-`p_axis` free-boundary reference solver and
local nonlinear current continuation. M6 qualifies a deliberately bounded
radius-0.02 current domain, including exact changed-current GEQDSK export with
report- and third-party-evidence binding. M7 adds the fully replayed qualified
PF-current response contract, exact-state frozen-source comparison and measured
workload gate. Accepted ADR-002 selects one independently callable server-side
Python scientific Kernel, a local containerized API/worker/data service,
Cloudflare Pages plus outbound Tunnel, and a thin browser. M8 now exposes that
science through strict `solver.kernel` v1 requests/responses, generated schemas,
transport-only TypeScript declarations, atomic artifact manifests and live
goldens. M9 adds a thin authenticated FastAPI adapter, durable one-worker SQLite
queue, verified content-addressed artifacts, backup/restore tooling and a
least-privilege local container boundary. M10 freezes the accessible visual and
product contract through deterministic code-native home/Explorer compositions.
M11 implements and acceptance-tests that contract as a production static React client with public
documentation, protected API-driven Explorer, fail-closed runtime schema
validation, signed coupled-domain controls, truthful preview/exact job states
and response-only R-Z visualization. Its repaired client also freezes the full
accepted capability, binds preview/exact responses to their requests and result
identities, preserves structured failure codes and carries a complete responsive
truth-state image matrix. The first release does not duplicate the Kernel in
TypeScript/WebAssembly. M12 adds verified server-generated downloads, a
deterministic complete ZIP, strict case import/export, bounded non-secret
IndexedDB history, presentation exports and explicit same-state exact-GEQDSK
recomputation; every scientific byte still originates from the Python Kernel.
M13 independently qualifies the live Kernel/API/browser path in Chromium,
Firefox and digest-pinned WebKit. M14 and the follow-up two-mode domain release
are accepted: the frozen 37-file client is live primarily at
`https://equilibrium.openfusionlab.com`, while `https://openfusionlab.com`
remains a compatibility entry that preserves path, query and fragment during
redirect. The authenticated single-Python-Kernel service is exposed only
through the healthy outbound Tunnel at `https://api.openfusionlab.com`.
Current-response exact/GEQDSK, four-family target-shape forward design,
connector outage, backup/restore, Pages/domain rollback and full restoration all
passed with zero open Critical/Major finding. The follow-up target-artifact
release also fixes canonical-order rejection of the asymmetric preset and
publishes integrity-verified coil-current and optional experimental GEQDSK
downloads. See
`docs/CLOUDFLARE_DEPLOYMENT.md` for live evidence and remaining M15 backup and
capacity limitations.

The target-shape workflow publishes its complete verified forward artifact
bundle, with a prominent signed PF-current CSV. Its expert matching controls
expose the qualified point-count and `eta` ranges: independent asymmetric cases
may use the accepted square direct path, while mirrored shared-current cases
start at two surface samples per unknown and use SVD least squares. The result
reports matrix shape, rank, condition, singular values, fit and hold-out errors.
An opt-in control can also run the generic Stage-2.5 exporter with either
explicit `(R0, B_ref)` or `(R0, signed target Ip)` scale input. In the latter,
the sole Python Kernel derives `B_ref` and cross-checks the integrated current;
it never overrides `CURRENT`. The resulting gfile, metadata and component NPZ
remain explicitly experimental (`production_ready=false`) and do not inherit
the certificate-bound exact-current qualification. When this physical export is
requested, the same coil-current CSV contains both normalized and SI ampere
values; without a physical scale the SI column is intentionally blank.

The static client has canonical English and Simplified Chinese routes under
`/en/...` and `/zh-Hans/...`. Locale changes presentation only: scientific
request bytes, hashes and downloadable files are invariant. Target shape,
magnetic axis, X points, midplane constraints, PF filament positions, matching
controls, flux decomposition, observables, diagnostics and safe GEQDSK inputs
are all visible in the client; frozen COCOS/sign/`2*pi` and sensitive numerical
thresholds remain read-only.

The accepted OFL-RSP-004 release runs web 1.3.1, service 1.4.0 and Kernel 1.2.0.
Its production Pages bundle is
`58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`;
all 46 remotely served files and four applicable real production-browser
journeys passed. Complete evidence is frozen in
[OFL-RSP-004 acceptance](workflow/tasks/OFL-RSP-004/acceptance.md).

Both Explorer modes now support bounded PF topology editing. Users can add or
remove complete mirrored pairs or independent filaments, within 2–16 current
groups and 32 filaments, and the matching-point minimum follows the submitted
topology.  PF-current controls expose a useful range of at least ten response
scales or ten percent of baseline current. The accepted radius-`0.02` exact
certificate is unchanged: wider converged calculations are explicitly
experimental, and high-risk/nonconverged calculations never publish a stale
equilibrium.  All scientific execution remains in the one Python Kernel.

The normalized forward solver is validated for four POP cases. An additional
standalone scientific-qualification path reconstructs the equations, geometry,
Green response, current, GEQDSK conventions, and q evidence without importing
production solver helpers. The canonical
GEQDSK passes fixed-format, non-square order, round-trip, physical, Q, and an
independently implemented fixed-width parser check. A follow-up external review
also passes FreeQDSK 0.5.2, eqdsk 0.8.0, and a provenanced FreeQDSK non-square
fixture. The overall grade is `PASS_WITH_LIMITATIONS` because the exact-X-point
QPSI boundary remains an explicit last-interior hold, not a direct separatrix
integral.

## Development workflow and roadmap

Material changes use the repository skill `$openfusionlab-delivery` and the
machine-checked loop:

```text
specification -> implementation -> adversarial review -> fix/re-review
              -> evidence-based acceptance -> stop
```

Start a task manifest with:

```bash
python3 scripts/workflow_gate.py init \
  --id OFL-<id> --title "<title>" --kind <kind> --risk <risk> \
  --output workflow/tasks/OFL-<id>/manifest.json
```

Validate it with `python3 scripts/workflow_gate.py validate <manifest> --gate
<gate>`. High/critical-risk work requires a fresh-context or detached review, and
unresolved critical/major findings cannot pass. See:

- [ROADMAP.md](docs/ROADMAP.md)
- [PROGRAM_EXECUTION_PLAN.md](docs/PROGRAM_EXECUTION_PLAN.md)
- [DEVELOPMENT_WORKFLOW.md](docs/DEVELOPMENT_WORKFLOW.md)
- [ADVERSARIAL_REVIEW_PROTOCOL.md](docs/ADVERSARIAL_REVIEW_PROTOCOL.md)
- [UI_DESIGN_AND_VALIDATION.md](docs/UI_DESIGN_AND_VALIDATION.md)
- [TOOL_AND_SKILL_POLICY.md](docs/TOOL_AND_SKILL_POLICY.md)
- [DEPLOYMENT_AND_SECRETS.md](docs/DEPLOYMENT_AND_SECRETS.md)
- [ADR-002-SINGLE-PYTHON-KERNEL.md](docs/ADR-002-SINGLE-PYTHON-KERNEL.md)
- [LOCAL_CONTAINER_ARCHITECTURE.md](docs/LOCAL_CONTAINER_ARCHITECTURE.md)
- [OPERATIONS_AND_RECOVERY.md](docs/OPERATIONS_AND_RECOVERY.md)
- [CLOUDFLARE_DEPLOYMENT.md](docs/CLOUDFLARE_DEPLOYMENT.md)
- [MANUAL_DEPLOYMENT_UPDATE.md](docs/MANUAL_DEPLOYMENT_UPDATE.md)
- [KERNEL_CONTRACT_V1.md](docs/KERNEL_CONTRACT_V1.md)
- [LOCAL_SERVICE_API.md](docs/LOCAL_SERVICE_API.md)
- [KERNEL_UI_CAPABILITY_MATRIX.md](docs/KERNEL_UI_CAPABILITY_MATRIX.md)
- [I18N_ARCHITECTURE.md](docs/I18N_ARCHITECTURE.md)
- [TARGET_GEQDSK_SCALE_INPUTS.md](docs/TARGET_GEQDSK_SCALE_INPUTS.md)

M13 real-service semantic parity, cross-browser, accessibility, visual and
performance qualification is accepted. M14 deployment and OFL-DOMAIN-002's
two-mode subdomain release, recovery, adversarial repair and rollback/restore
are accepted. OFL-TARGET-002's asymmetric identity repair and verified target
artifact release and OFL-UI-003's bilingual Kernel-capability/explicit-scale
release are also accepted. Independent M15 availability/capacity
qualification is next and has not started.
Every milestone repeats specification, implementation, detached adversarial
review, repair and acceptance.

## Run the production web client

The static application lives under `web/` and contains no scientific solver.
It obtains all truth, geometry and diagnostics from the local service and one
Python Kernel.

Run these commands with `web/` as the working directory so the project-local
Playwright browser path resolves consistently:

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm run contracts:check
npm run i18n:check
npm run test:unit
npm run build
npm run test:e2e
npm run test:parity
npm run test:qualification:host
```

Complete M13 release qualification, including live Python evidence, service,
two independent GEQDSK readers, Chromium/Firefox, digest-pinned WebKit, source
checksums and the complete Python repository:

```bash
.venv/bin/python scripts/run_browser_qualification.py
```

See [web/README.md](web/README.md),
[WEB_CLIENT_ARCHITECTURE.md](docs/WEB_CLIENT_ARCHITECTURE.md) and
[LOCAL_DATA_WORKFLOWS.md](docs/LOCAL_DATA_WORKFLOWS.md). M12 freezes verified
downloads, strict import and bounded IndexedDB history; M13 freezes live
semantic parity, three-engine qualification and measured performance budgets.

Freeze and verify the exact Pages bundle without exposing credentials:

```bash
.venv/bin/python -m deployment.cloudflare_release assets \
  --root web/dist --output output/deployment/web-dist-manifest.json
.venv/bin/python -m deployment.cloudflare_release verify-assets \
  --root web/dist --manifest output/deployment/web-dist-manifest.json
```

Cloudflare inventory/plan/apply commands, required token permissions, staged
preview ordering, remote validation and rollback are documented in
[CLOUDFLARE_DEPLOYMENT.md](docs/CLOUDFLARE_DEPLOYMENT.md). `.env` is parsed as
data and no secret value is accepted on these command lines.

For routine handoff and future manual updates, use
[MANUAL_DEPLOYMENT_UPDATE.md](docs/MANUAL_DEPLOYMENT_UPDATE.md). It separates
frontend-only, service/Kernel and schema-migration release lanes; records the
current outside-Git runtime paths; and includes validation and data-aware
rollback steps. The existing Pages project uses Direct Upload, so `git push`
alone does not update the public site.

The live browser gate is executable in three explicit modes:

```bash
.venv/bin/python -m scripts.run_remote_browser_qualification \
  --origin https://<deployment>.openfusionlab.pages.dev --mode preview \
  --output output/deployment/preview-browser.json
.venv/bin/python -m scripts.run_remote_browser_qualification \
  --origin https://equilibrium.openfusionlab.com --mode production --env .env \
  --output output/deployment/production-browser.json
.venv/bin/python -m scripts.run_remote_browser_qualification \
  --origin https://equilibrium.openfusionlab.com --mode outage \
  --output output/deployment/outage-browser.json
```

`SameSite=Strict` is not weakened: the complete authenticated browser journey
runs only at the final product subdomain. Pre-production `pages.dev` checks are
static, readiness/protected-preflight and Python protocol checks. The root host
does not calculate; its accepted client redirects to the product subdomain.

## Inspect the accepted product design evidence

M10 is isolated under `design/`: semantic tokens, product rules, display-only
fixtures, a static responsive prototype, 18 deterministic screenshots and
manual/adversarial evidence. It makes no service request and imports no
scientific code.

```bash
npm install --prefix design --ignore-scripts --no-audit --no-fund
PLAYWRIGHT_BROWSERS_PATH=design/.browsers npm --prefix design exec playwright install chromium
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
  .venv/bin/python design/scripts/build-plot-fixture.py --check
npm --prefix design run validate
npm --prefix design run capture
```

See [design/README.md](design/README.md),
[PRODUCT_CONTRACT.md](design/PRODUCT_CONTRACT.md), and the M10
[acceptance record](workflow/tasks/OFL-UI-001/acceptance.md). Kernel v1 currently
qualifies only `symmetric_baseline` for the interactive case control.

## Run the transport-neutral Python Kernel

The Kernel is the sole product-facing scientific implementation.  It can be
used without FastAPI, SQLite, Docker, Cloudflare or Node:

```bash
python -m solver.kernel.cli capabilities
python -m solver.kernel.cli execute \
  --request reference/inputs/kernel_v1/forward.request.json
python -m solver.kernel.cli execute \
  --request reference/inputs/kernel_v1/exact-geqdsk-zero.request.json \
  --artifacts output/kernel-exact-geqdsk
```

`preview` is always a non-equilibrium diagnostic.  A client-supplied `forward`
case is a numerically validated reference equilibrium but is not production
GEQDSK-authorized. An optional complete forward `physical_config` may attach an
internally validated experimental gfile without changing that truth flag. Such
a request requires a fresh out-of-band artifact directory and fails atomically
instead of returning success without files.
`exact_geqdsk` is the certificate-, report- and external-
reader-bound export path.  Requests carry no server path or secret; optional
artifact output is an out-of-band CLI/Python argument.

Regenerate/check the v1 machine contract and real scientific goldens with:

```bash
python scripts/generate_kernel_contracts.py --check
python scripts/generate_kernel_goldens.py --check
python -m pytest tests/kernel -q
```

The generator and live tests target
`reference/expected_outputs/kernel_v1_1_0/` for Kernel 1.1.0. The accepted
Kernel 1.0.0 corpus in `reference/expected_outputs/kernel_v1/` remains
byte-frozen; releases add a versioned corpus instead of rewriting it.

See [KERNEL_CONTRACT_V1.md](docs/KERNEL_CONTRACT_V1.md) for operation payloads,
truth labels, COCOS/sign/normalization conventions, failure semantics, immutable
Python values, JSON Schema/TypeScript output and artifact verification.

## Run the local service boundary

Install the service/test extras in the project environment:

```bash
.venv/bin/python -m pip install -e '.[test,service]'
```

The API delegates all science to `solver.kernel`; exact and exact-GEQDSK work
runs in a disposable, deadline-supervised child. Production Compose exposes no
host port, uses an internal API origin bridge, and gives worker/backup no
network. Protected files and persistent data must be outside the repository;
protected files are mode `0600`, non-symlink, and owned by container UID 10001.
SQLite schema v2 makes job events append-only and cold restore revokes sessions,
workers, leases and active child identities.

```bash
python -m service.cli provision-secrets \
  --verifier /srv/openfusionlab/secrets/password.verifier \
  --pepper /srv/openfusionlab/secrets/token.pepper
python -m pytest tests/service -q
docker build -f deployment/Dockerfile \
  -t openfusionlab-equilibrium-service:1.0.0 .
```

See [LOCAL_SERVICE_API.md](docs/LOCAL_SERVICE_API.md) for endpoint/auth/CSRF
contracts, queue state, storage layout, Compose use, integrity checks and an
executable backup/restore drill. The service never reads `.env` implicitly and
never accepts the raw password as a container environment variable.

## Environment

Python 3.11 or newer is required. Use a project-local environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[test]'
```

Core dependencies are NumPy, SciPy, SymPy, and Matplotlib. No system Python,
Mathematica, or MATLAB installation is modified. In a managed environment where
Matplotlib cannot write below the home directory, set:

```bash
export MPLCONFIGDIR=/tmp/openfusionlab-matplotlib
```

Third-party GEQDSK validation dependencies are optional and pinned separately:

```bash
.venv/bin/python -m pip install -e '.[test,external-geqdsk]'
```

They are development/test dependencies only and are not imported by either
runtime solver.

FastAPI, Uvicorn and Argon2 are optional service dependencies and can be added
with `.[service]`; the scientific Kernel remains independently importable.

## Original sources

The ten pre-existing POP case directories, `JXLIU_POP_2022.pdf`, and the parent
`g_eqdsk_format.pdf` are immutable references. They are intentionally not moved,
rewritten, or deleted. `src-grid400`/`build-grid400` copies are retained even when
they differ only by grid resolution.

The path-complete source audit is in [SOURCE_INVENTORY.md](docs/SOURCE_INVENTORY.md).
The original roles are documented in:

- [MATHEMATICA_ANALYSIS.md](docs/MATHEMATICA_ANALYSIS.md)
- [MATLAB_CONTOUR_ANALYSIS.md](docs/MATLAB_CONTOUR_ANALYSIS.md)
- [FORTRAN_MATCHING_ANALYSIS.md](docs/FORTRAN_MATCHING_ANALYSIS.md)
- [CODE_MAP.md](docs/CODE_MAP.md)
- [DISCREPANCIES.md](docs/DISCREPANCIES.md)

## Run a normalized equilibrium

Canonical symmetric baseline:

```bash
python -m solver.reference.cli \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline
```

Use `--overwrite` only for a directory carrying this solver's output marker.
Other checked-in normalized cases are:

- `symmetric_high_elongation.json`
- `asymmetric_baseline.json`
- `nonunit_triangularity.json`

Each output bundle contains versioned JSON diagnostics, coefficient and current
CSVs, axis/X/LCFS/matching geometry, total/plasma/coil flux in CSV and NPZ, a
preview PNG, and a convergence-summary pointer. Arrays use `(Z,R)=(NZ,NR)` order.

The four-case values and topology checks are in
[REPRODUCTION_STATUS.md](docs/REPRODUCTION_STATUS.md).

## Run the frozen-source PF preview

First generate the normalized symmetric anchor, then run:

```bash
python -m solver.response.cli \
  --request reference/inputs/frozen_source_preview_zero.json \
  --output output/frozen_source_preview_zero
```

The request supplies a complete signed normalized current delta for every PF
group. The bundle contains truth-labelled JSON, an `(NZ,NR)` NPZ field, tracked
critical points, the ray-root separatrix proxy, an independently checked response
Jacobian CSV, and a PNG. Its immutable contract is:

```text
model = frozen_source_preview
is_equilibrium = false
geqdsk_export_allowed = false
```

The response uses a content-addressed read-only anchor, checks every group against
direct filament Green values, compares implicit derivatives with adaptive
`h`/`h/2` central differences, and reports separate ellipsoidal, combined-flux,
and critical-displacement trust components. Outside the internal trust region a
nonlinear frozen-source field may still be shown with a warning, but linear
prediction is suppressed. Failures contain no old arrays. See
[FROZEN_SOURCE_PREVIEW.md](docs/FROZEN_SOURCE_PREVIEW.md).

## Run the exact free-boundary anchor and qualified M6 export

```bash
python -m solver.free_boundary.cli \
  --request reference/inputs/free_boundary_anchor.json \
  --output output/free_boundary_anchor
```

The bundle contains raw plasma/coil/total `(NZ,NR)` fields, a separately named
axis-zero presentation field, LCFS/critical/current/history CSVs, invariant and
bridge evidence, and a PNG.  The exact M6 export path is qualified only inside
the frozen certificate; it must not be mistaken for arbitrary-current support:

```text
model = solovev_free_boundary_fixed_ip_paxis
is_equilibrium = true only after all residual/topology gates pass
qualification_status = qualified_local_v1 (inside certificate only)
exact_geqdsk_qualified = true (only in the export successor)
geqdsk_export_allowed = requires M6 report + external validation evidence
```

Reproduce the local path matrix with:

```bash
python scripts/run_free_boundary_qualification.py
python -m pytest tests/free_boundary -q
```

See [FREE_BOUNDARY_METHOD.md](docs/FREE_BOUNDARY_METHOD.md),
[FREE_BOUNDARY_QUALIFICATION.md](docs/FREE_BOUNDARY_QUALIFICATION.md), and
[ADVERSARIAL_REVIEW_M6.md](docs/ADVERSARIAL_REVIEW_M6.md).  Reproduce the
evidence-bound endpoint export with:

```bash
python scripts/finalize_m6_exact_export_domain.py
python scripts/export_m6_exact_geqdsk.py
```

## Run convergence scans

```bash
python scripts/run_convergence.py \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline/convergence_summary.json
```

The frozen 50/100/200 integration-grid, eta, matching-row, curve-resampling, and
Green-epsilon reference is
`reference/expected_outputs/symmetric_baseline_convergence.json`. Interpretation
and acceptance gates are in [CONVERGENCE_REPORT.md](docs/CONVERGENCE_REPORT.md).

## Export GEQDSK

First generate the Stage-2 baseline output, then run:

```bash
python -m solver.geqdsk.cli export \
  --result output/symmetric_baseline/result.json \
  --config reference/inputs/geqdsk_physical_scale.json \
  --output output/symmetric_baseline/gfile
```

The exporter verifies and reruns the normalized result before conversion. It
writes atomically:

- `gfile`: classic GEQDSK only;
- `gfile.metadata.json`: scales, signs, `2*pi`, diagnostics, Q method, hashes,
  compatibility and experimental status;
- `gfile.components.npz`: physical plasma, coil, total, and analytic flux fields.

The example physical values are explicit demonstration inputs, not values inferred
from the POP paper. It uses `R_ref=1.7 m`, `B_ref=3.2 T`, a `65x67` grid,
boundary pressure zero, boundary `F=RCENTR*BCENTR`, and `LIMITR=0`.

Validate or inspect a file:

```bash
python -m solver.geqdsk.cli validate output/symmetric_baseline/gfile
python -m solver.geqdsk.cli inspect output/symmetric_baseline/gfile
```

The canonical g-file SHA-256 and numerical summary are frozen in
`reference/expected_outputs/symmetric_baseline_geqdsk_summary.json`. See:

- [NORMALIZATION_TO_SI.md](docs/NORMALIZATION_TO_SI.md)
- [GEQDSK_SPEC.md](docs/GEQDSK_SPEC.md)
- [GEQDSK_FIELD_MAPPING.md](docs/GEQDSK_FIELD_MAPPING.md)
- [Q_PROFILE_METHOD.md](docs/Q_PROFILE_METHOD.md)
- [GEQDSK_VALIDATION.md](docs/GEQDSK_VALIDATION.md)
- [EXTERNAL_GEQDSK_VALIDATION.md](docs/EXTERNAL_GEQDSK_VALIDATION.md)
- [COCOS_CONVENTION.md](docs/COCOS_CONVENTION.md)
- [GEQDSK_LIMITATIONS.md](docs/GEQDSK_LIMITATIONS.md)

Reproduce the external evidence:

```bash
python scripts/validate_external_geqdsk.py \
  --gfile output/symmetric_baseline/gfile \
  --external-fixture reference/external/freeqdsk-0.5.2/test_2.geqdsk \
  --output reference/expected_outputs/external_geqdsk_validation.json
```

## Tests

Fast suite without convergence/paper-case slow tests:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest -m 'not slow' -q
```

Core analytic/regression/GEQDSK suite:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest tests/unit tests/regression tests/geqdsk -q
```

Frozen-source response suite:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest tests/response -q
```

Complete suite, including frozen convergence checks:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
```

Independent scientific qualification:

```bash
python3 scripts/run_scientific_qualification.py
python3 -m pytest tests/qualification/test_independent_science.py -q
```

Core suite without optional external readers:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest -m 'not external_geqdsk' -q
```

External compatibility suite (must not skip in the review environment):

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest -m external_geqdsk -q
```

Original-source integrity:

```bash
sha256sum -c --quiet reference/original_checksums.sha256
```

## Frozen conventions

- right-handed `(R,phi,Z)` coordinates;
- `psi=R A_phi=Phi_p/(2*pi)`, in Wb/rad;
- `B_R=-psi_Z/R`, `B_Z=psi_R/R`, with no additional `2*pi`;
- `-dp_hat/dpsi_hat=a`, `-F_hat dF_hat/dpsi_hat=b`;
- `J_phi_hat=-a R_hat-b/R_hat`;
- SciPy elliptic integrals receive `m=k^2`;
- all physical scales, field/current signs, profile references, and limiter modes
  are explicit inputs.
- the canonical GEQDSK convention is COCOS 3.

Do not change these conventions without updating the physics specification,
independent tests, frozen outputs, and discrepancy record.

## Current limitations and next milestone

The complete milestone report is
[STAGE_1_2_2_5_REPORT.md](docs/STAGE_1_2_2_5_REPORT.md), and the live transfer
state is [HANDOFF.md](HANDOFF.md).

The accepted changed-current physics and numerical contracts are:

- [PF_CURRENT_RESPONSE_MODEL.md](docs/PF_CURRENT_RESPONSE_MODEL.md)
- [INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md](docs/INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md)
- [ADR-001-PF-RESPONSE-MODEL.md](docs/ADR-001-PF-RESPONSE-MODEL.md)
- [M3_BENCHMARK_PLAN.md](docs/M3_BENCHMARK_PLAN.md)

M4 `frozen_source_preview` is implemented, adversarially repaired, and remains
`is_equilibrium=false`. M5's bridge-qualified exact anchor and local nonlinear
continuation are accepted.  M6's fixed local domain, independent FreeGS check,
exact GEQDSK/COCOS validation and evidence-bound exporter are accepted after
detached attack, repair and re-review.  It does not qualify the 257-by-261 stress
configuration, arbitrary PF changes, or any unsupported shape branch.

The external format/COCOS review and M2 standalone scientific qualification are
complete. The latter passed detached build review, repair, and detached re-review
with the exact-X q endpoint retained as an explicit limitation. Its evidence is
summarized in [SCIENTIFIC_QUALIFICATION.md](docs/SCIENTIFIC_QUALIFICATION.md).
M7 is accepted after detached adversarial review and full endpoint replay.  Its
reference workload is about 0.097 s for a prepared exact-state preview, 110.4 s
for one exact nonzero continuation and 5.7 s for exact GEQDSK construction at a
345.5 MiB process peak. M9 implements the selected one-Kernel local
API/worker/SQLite/artifact/backup container boundary and is subject to the same
detached attack, repair and acceptance gate before product design begins.
