# OFL-DOMAIN-002 — acceptance

## Decision

**PASS** at accepted evidence ref
`308c874aa0027b82ad7012de26a59a65bb9fc0bf`.

The two-mode product-domain release satisfies every scoped done condition after
detached adversarial review, repair and focused detached re-review. The one
Major finding is resolved; no finding or task requirement is waived as a
limitation.

## Accepted production behavior

- `https://equilibrium.openfusionlab.com` is the primary Pages origin for both
  PF-current response and target-shape forward design.
- `https://openfusionlab.com` remains a compatibility entry and preserves path,
  query and fragment while redirecting to the product origin.
- `https://api.openfusionlab.com` still reaches one server-side Python Kernel
  through the outbound-only Tunnel; the API has no host port and the worker has
  no network.
- Current-response exact results and GEQDSK remain certificate-gated. Target
  design is a validated forward-only result and remains GEQDSK-ineligible.
- Interrupted task-domain creation, activation and inverse operations are
  resumable only from their digest-bound private journals; unrelated or drifted
  Cloudflare state fails closed.
- Failed, cancelled, offline, stale or integrity-mismatched work is never shown
  or exported as a successful equilibrium.

## Acceptance evidence

| Gate | Evidence |
|---|---|
| Complete Python repository after repair | 606 passed, 1 inherited FreeGS environment skip in 639.23 s |
| Browser unit/build/local E2E | 75 unit tests, production build and 45 Chromium tests passed; eager JS 252896 B raw / 79240 B gzip |
| Production remote validation | 34 assets, HTTPS/headers/CSP/cache/SPA/API readiness and Kernel 1.0.0 passed |
| Production Chromium | 4 applicable passed in 111.07 s: legacy redirect, current exact/GEQDSK and target forward/artifact workflows |
| Connector outage | 2 applicable passed in 6.36 s with no stale result or export success |
| Local container boundary | 24/24 checks passed; service 1.1.0, schema 3, no host port, one networkless worker |
| Persistent data | 24 jobs, 0 active, 13 bundles and SQLite integrity OK; 88-file online backup and fresh-root networkless restore passed |
| Recovery rehearsal | Pages inverse, domain/CNAME inverse and predecessor Pages inverse passed, followed by fresh inventory/plan/journal restoration and requalification |
| Adversarial repair | six focused partial-operation attacks and 33 adjacent tests passed in a detached tree; no open finding |
| Architecture and frozen science | one Python Kernel, no browser scientific implementation, all 3618 original checksums passed |
| Canonical GEQDSK | unchanged SHA-256 `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| Workflow | specification, implementation, detached review, fix/re-review and acceptance gates passed |

The inherited FreeGS 0.8.2 skip is caused by its Python 3.14/NumPy 2 critical-
point incompatibility. The frozen independent physics and third-party GEQDSK
evidence does not depend on that optional execution path.

## Frozen release identities

- Pages bundle SHA-256:
  `76ec52316ee256dbc36587c5754187ed818cb87c59df11286d9de47a4d90b44e`;
- service image:
  `openfusionlab-equilibrium-service:1.1.0-domain002-fix1`;
- image ID:
  `sha256:bdc9cac3f9571f9480510e1d85e421665ad17c25b21d24bf67858f2f424a2c6e`;
- redacted final Cloudflare inventory SHA-256:
  `6db8f22d9ec2efd2f4077e809cabfa6a679b5fec7740593d0276960566200d02`.

## Program-level constraints, not task waivers

The protected single-operator beta, campus desktop/local disk/single worker,
physically non-independent backup, bounded-current domain, exact-X QPSI endpoint
policy and conversation-exposed deployment token remain explicit M15 inputs.
They were frozen before this task or deliberately placed outside its scope; no
review finding is accepted in place of a repair. M15 must independently qualify
availability, capacity, off-host backup and token rotation before a broader
release claim.

## Scope confirmation

No registration system, browser/TypeScript/WASM solver, second Kernel,
unrestricted free-boundary model, reverse-LCFS expansion, target-design GEQDSK,
physics/sign/COCOS/normalization/`2*pi` change, original-source edit or unrelated
DNS mutation was introduced. This acceptance stops at OFL-DOMAIN-002 and does
not begin M15.
