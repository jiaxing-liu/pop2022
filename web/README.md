# OpenFusionLab web client

`web/` is the production static client for the OpenFusionLab public site and
Equilibrium Explorer. It is deliberately thin: the browser validates,
transports and renders Python Kernel responses, but contains no Solov'ev,
Grad-Shafranov, Green-function, free-boundary, q-profile or GEQDSK algorithm.

## Local setup

From this directory:

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm run contracts:check
npm run i18n:check
npm run test:unit
npm run build
```

For development against the loopback API, set only the non-secret origin in the
shell used to launch Vite:

```bash
VITE_OFL_API_ORIGIN=http://127.0.0.1:8000 npm run dev
```

Production builds reject a non-HTTPS API origin. The same validated origin is
inserted into the build-time Content Security Policy, so a default production
bundle can connect only to itself and `https://api.openfusionlab.com`.

The Chromium suite reuses the project-local browser installed for the accepted
design milestone:

```bash
npm run test:e2e
```

If that browser cache is absent, install Chromium into a project-local cache;
do not install a system browser for this project.

## Contract ownership

`npm run contracts` copies the Python-owned TypeScript transport declarations
and JSON Schema from `reference/contracts/kernel/v1/`, then generates a
standalone Ajv validator and immutable JSON/TypeScript copies of the accepted
interactive capability. It also freezes the target-design physical template
identity and compact request schema used by both explicit GEQDSK scale modes.
`npm run contracts:check` is non-mutating and fails if
any generated file or its SHA-256 manifest drifts. The service independently
recomputes the capability certificate, while the client compares every accepted
identity/vector/domain field before it enables computation.

The validator is loaded only when a scientific response is requested. This
keeps public routes smaller while preserving runtime fail-closed validation.
The D3 contour dependency draws visual isolines only; LCFS/boundary, magnetic
axis, X points, truth, success and export eligibility always come from the
Kernel response.

## Verified local data

M12 adds owner-scoped Kernel manifest retrieval, bounded streaming and
path/media/length/SHA-256 verification before individual downloads. A complete
ZIP retains unchanged Kernel bytes and adds separate case/package manifests.
The strict `openfusionlab_case` JSON can be inspected or stored in capped
IndexedDB v1; it is labelled not recomputed and can restore only inputs for a
fresh validation/preview cycle. SVG/PNG snapshots are presentation-only.

The current-response mode requires an independent `exact_geqdsk` job. The
browser submits the full accepted physical preset generated from the repository
and verifies same-state, same-current and production-ready truth before exposing
its artifacts. Target-shape design always exposes the verified forward bundle,
including a prominent PF-current CSV, and may explicitly request a separately
labelled experimental gfile using either `(R0, B_ref)` or `(R0, signed target
Ip)`. The Python Kernel resolves the full configuration and returns submitted,
derived and calculated SI quantities. That file remains
`production_ready=false` and is not free-boundary-qualified. There is no
browser GEQDSK writer and no hidden physical default in either path.

English and Simplified Chinese use canonical `/en/...` and `/zh-Hans/...`
routes. React Intl changes presentation only; scientific payloads, identities
and downloaded bytes remain locale-independent. Run `npm run i18n:check` to
enforce catalog parity and ICU-message compilation.

M13 owns full real-service Python-to-browser golden parity, Firefox/WebKit and
performance qualification; deployment remains M14.

See [WEB_CLIENT_ARCHITECTURE.md](../docs/WEB_CLIENT_ARCHITECTURE.md) and the
[M12 task specification](../workflow/tasks/OFL-DATA-001/task-spec.md).
