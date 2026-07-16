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
interactive capability. `npm run contracts:check` is non-mutating and fails if
any generated file or its SHA-256 manifest drifts. The service independently
recomputes the capability certificate, while the client compares every accepted
identity/vector/domain field before it enables computation.

The validator is loaded only when a scientific response is requested. This
keeps public routes smaller while preserving runtime fail-closed validation.
The D3 contour dependency draws visual isolines only; LCFS/boundary, magnetic
axis, X points, truth, success and export eligibility always come from the
Kernel response.

## Scope boundary

M11 intentionally leaves scientific artifact download, case import and local
history disabled. Those features belong to M12 and must bind every artifact to
the visible exact result identity and verified server manifest. M13 owns full
Python-to-browser golden parity and Firefox/WebKit qualification; deployment is
M14.

See [WEB_CLIENT_ARCHITECTURE.md](../docs/WEB_CLIENT_ARCHITECTURE.md) and the
[M11 task specification](../workflow/tasks/OFL-WEB-001/task-spec.md).
