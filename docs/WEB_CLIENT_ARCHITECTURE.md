# Web client architecture

## Purpose and authority boundary

The M11–M12 web application is a static presentation, transport and local-data
layer around one
maintained Python scientific Kernel. It does not duplicate scientific
computation in TypeScript or WebAssembly.

```text
browser UI
  -> credentialed, CSRF-protected versioned HTTP contract
  -> local FastAPI queue/service
  -> one Python Kernel worker
  -> schema-valid truth, geometry, diagnostics and immutable identities
  -> browser runtime validation and display
```

Only the Python Kernel decides whether a result is an equilibrium, whether it
is qualified, which LCFS/boundary and critical points are authoritative, and
whether GEQDSK export is allowed. D3-derived contours are explicitly labelled
display isolines and are discarded if the display algorithm fails.

## Product routes

| Route | Access | Responsibility |
|---|---|---|
| `/` | public | project purpose, one-Kernel architecture and limits |
| `/model` | public | equations, COCOS 3, signs, normalization and scope |
| `/guide` | public | preview/exact/download/import workflow and failure semantics |
| `/formats` | public | result identity, verified packages, formats and provenance |
| `/login` | public | one-use challenge login; no credential persistence |
| `/explorer` | authenticated | qualified current editing, preview, exact jobs, diagnostics, verified data and local history |

The current-response mode exposes only its certificate-bound
`symmetric_baseline` case. The separate target-shape mode publishes four trusted
forward families and editable axis, X-point, midplane and PF-filament
coordinates. Target results are not admitted into the changed-current
certificate domain.

## Contract generation and runtime validation

The Python-owned source is:

- `reference/contracts/kernel/v1/kernel-contracts.ts`;
- `reference/contracts/kernel/v1/kernel-response.schema.json`.

`web/scripts/sync-contracts.mjs` copies these artifacts byte-for-byte, records
their SHA-256 values, generates an Ajv standalone validator at build time and
generates JSON/TypeScript copies of the complete accepted interactive capability
from `supported_current_domain.json`. M12 also generates the complete accepted
physical GEQDSK preset from `exact-geqdsk-zero.request.json` plus its canonical
SHA-256. It separately freezes the target-design starting physical preset from
`target_design_geqdsk_physical_scale.json`; users may replace its scale through
explicit Mode A inputs or a Mode B current constraint, while the browser cannot
fill scale/profile/sign fields from hidden defaults. Because Python and JavaScript
serialize integral-valued JSON numbers differently (`0.0` versus `0`), the
Python-canonical SHA-256 is frozen in the tracked
`target_design_geqdsk_physical_config.identity.json` certificate. A Python test
recomputes that certificate from the source mapping. The browser consumes the
certificate but still compares the complete numerical mapping, so the
cross-runtime identity rule does not weaken field-level validation.
Ajv is therefore a development dependency rather than a runtime compiler; the
production Content Security Policy does not need `unsafe-eval`. The standalone
validator is a lazy chunk loaded only for capabilities, preview and exact-job
responses.

After schema validation, the adapter additionally enforces operation-specific
truth and identity invariants. A preview must match its request ID, capability,
case, certificate, anchor, ordered groups, signed deltas, baseline/scales and
resulting currents, and must have both `is_equilibrium=false` and
`geqdsk_export_allowed=false`. An exact success must match its retained complete
request, exact job kind, SHA-256 result identifier, certificate, anchor, ordered
groups/currents and equal provenance/data state IDs, with both truth flags true.
Version, schema, identity or truth mismatch fails closed before render.

For target forwards, current-group identity is an exact unique set rather than
JSON property order. Preset order is presentation-only. The adapter requires
`forward/coil_currents.csv`; an opted-in experimental export requires exactly
the gfile, metadata and component NPZ descriptors, while an opted-out response
must contain none of them. Every byte still passes the ordinary descriptor and
SHA-256 download boundary.

Deployable chunks, styles and fonts use the web package semantic version as an
asset namespace (`assets/v<semver>/...`). Files remain content-hashed and
immutable inside one namespace; any release that changes their bytes bumps the
package version. Production validation first probes custom-domain propagation
through attempt-unique query keys and fetches a canonical immutable URL only
after the probe matches the frozen manifest. This prevents the catch-all SPA
fallback from becoming a cached JavaScript response during an edge rollout.

## Current-domain transport

The API publishes the accepted case, certificate ID, exact-anchor ID, ordered
group IDs, signed baseline currents, per-group scales and normalized radius.
The service recomputes the content-addressed certificate and validates these
values against accepted repository records at startup. The browser compares the
complete service capability to its generated accepted record and accepts input
only when

```text
sqrt(sum(((I_i - I0_i) / scale_i)^2)) <= radius
```

and never clips. Because the qualified perturbations are about `1e-7` while
some signed totals are about `1e2`, the browser mirrors the Python
`SupportedCurrentDomain.membership_roundoff_bound`: an eight-epsilon
subtraction/input bound per normalized coordinate plus the 256-epsilon relative
radius allowance. This admits a decimal representation of the mathematical
boundary without expanding the qualified domain in a physically meaningful
way. A deliberate outside point remains rejected and its original text/value
is retained.

## Async and truth-state model

- Preview is debounced by 280 ms, carries a random request ID and input revision,
  and cancels the prior fetch. Reducer identity/revision checks independently
  reject a late response.
- Preview displays/copies the content-derived Kernel `request_sha256`; its
  random request ID remains a separately labelled transport correlation value.
- Exact submission uses a printable `crypto.randomUUID()` idempotency key.
- The service queue is polled at 1.2 s while visible and 5 s while hidden.
- Queue, running, cancellation, cancelled, timeout, interruption, failure,
  warning and success are distinct accessible states.
- Changing an input after exact success retains the old record only as labelled
  prior/stale evidence. It is never displayed or exported as current truth.
- Exact display identity is the Kernel state ID, never the job ID or request ID.
- Stable service/contract error code and human message remain separate through
  adapter, reducer, truth banner and attempted-run diagnostics.
- A 401 clears the in-memory CSRF token and returns to login. Offline and
  contract failures remove scientific plots and show explicit diagnostics.

## R-Z rendering

The response grid is `(NZ, NR)`, `axis_order=[Z,R]`, and is indexed
`psi[zIndex][rIndex]`. R is horizontal, increasing Z is upward, and the SVG
preserves equal physical aspect. Tests use an asymmetric 3-by-5 field
`psi(R,Z)=R+10Z`, compare at least ten indexed positions and deliberately inject
a transposition. Kernel-returned boundary/LCFS, magnetic axis and X points are
overlaid independently of the optional display contours.

## Authentication and client-side data

- Every API call uses the configured exact origin and `credentials: include`.
- Login first obtains a one-use challenge; the post-login session CSRF value
  lives only in the `ApiClient` instance.
- The browser never writes credentials, CSRF values or results to
  `localStorage` or `sessionStorage`, and production source contains no response
  logging.
- Cookies remain Secure, HttpOnly, SameSite Strict service cookies. Browser
  code cannot read them.
- Production builds require an HTTPS API origin and substitute that exact
  origin into `connect-src`. Scripts, styles and fonts are local; the CSP has no
  unsafe-eval or unsafe-inline permission.
- IndexedDB v1 stores only strict, hash-bound case records. It is capped at 20
  records, 5 MiB each and 50 MiB total, never stores binary artifacts or
  authentication material, rejects unknown newer versions and fails separately
  from compute/downloads.
- Kernel artifacts are streamed under signed byte ceilings and verified against
  the exact Kernel manifest before a Blob is created. Complete ZIPs contain
  unchanged scientific bytes plus distinct Kernel, case and package manifests.
- Imported records are labelled not recomputed and can restore only current
  inputs through the ordinary validation/preview path; they do not grant server
  download authority or install scientific truth.

The complete integrity, ZIP, case-record, history and explicit GEQDSK rules are
in `docs/LOCAL_DATA_WORKFLOWS.md`.

## Direct dependency record

All packages are exact-pinned in `web/package-lock.json` and installed from the
public npm registry. Runtime packages remain isolated from the Python
scientific environment.

| Package | Version | License | Scope and source |
|---|---:|---|---|
| `@fontsource-variable/instrument-sans` | 5.2.8 | OFL-1.1 | bundled runtime font; Fontsource GitHub/npm |
| `@fontsource-variable/jetbrains-mono` | 5.2.8 | OFL-1.1 | bundled numeric font; Fontsource GitHub/npm |
| `d3-contour` | 4.0.2 | ISC | display-only isolines; D3 GitHub/npm |
| `fflate` | 0.8.2 | MIT | deterministic browser ZIP packaging after byte verification; 101arrowz GitHub/npm |
| `react` | 19.2.7 | MIT | UI runtime; React GitHub/npm |
| `react-dom` | 19.2.7 | MIT | DOM runtime; React GitHub/npm |
| `react-router-dom` | 7.18.1 | MIT | local route runtime; Remix GitHub/npm |
| `@playwright/test` | 1.61.1 | Apache-2.0 | development browser tests; Microsoft GitHub/npm |
| `@testing-library/react` | 16.3.2 | MIT | development component tests; Testing Library GitHub/npm |
| `@testing-library/user-event` | 14.6.1 | MIT | development interaction tests; Testing Library GitHub/npm |
| `@types/d3-contour` | 3.0.6 | MIT | development types; DefinitelyTyped GitHub/npm |
| `@types/node` | 24.13.3 | MIT | build/test types; DefinitelyTyped GitHub/npm |
| `@types/react` | 19.2.17 | MIT | development types; DefinitelyTyped GitHub/npm |
| `@types/react-dom` | 19.2.3 | MIT | development types; DefinitelyTyped GitHub/npm |
| `@vitejs/plugin-react` | 6.0.3 | MIT | build only; Vite GitHub/npm |
| `ajv` | 8.20.0 | MIT | build-time standalone schema generation; Ajv GitHub/npm |
| `axe-core` | 4.12.1 | MPL-2.0 | development accessibility smoke; Deque GitHub/npm |
| `fake-indexeddb` | 6.2.5 | Apache-2.0 | development-only IndexedDB lifecycle and bound tests; dumbmatter GitHub/npm |
| `jsdom` | 29.1.1 | MIT | development unit DOM; jsdom GitHub/npm |
| `typescript` | 7.0.2 | Apache-2.0 | build/typecheck; Microsoft GitHub/npm |
| `vite` | 8.1.4 | MIT | build/dev server; Vite GitHub/npm |
| `vitest` | 4.1.10 | MIT | development unit tests; Vitest GitHub/npm |

On 2026-07-16, both the production-only and complete project-local dependency
trees returned zero known npm advisory findings. This is time-specific evidence,
not a permanent security guarantee.

## Verification commands

```bash
npm --prefix web run contracts:check
npm --prefix web run test:unit
npm --prefix web run build
npm --prefix web run test:e2e
python3 scripts/check_single_kernel_architecture.py
python -m pytest tests/service tests/workflow/test_single_kernel_architecture.py -q
```

The browser suite covers deterministic Chromium screenshots and behavior for
home, preview, exact, stale/failure truth, verified downloads, tamper rejection,
ZIP/case import/history, explicit GEQDSK progress/success and mobile/reflow. It
also covers all job terminal states, stale response rejection, no-script,
login/session/offline failures, coupled-domain boundaries, non-square
coordinates, contour isolation, keyboard/touch targets, reduced motion and
serious/critical axe findings. Firefox/WebKit, real-service browser golden
parity and performance budgets remain M13 work.
