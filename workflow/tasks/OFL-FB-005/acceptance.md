# OFL-FB-005 — acceptance

## Decision

PASS_WITH_LIMITATIONS.  M6 qualifies the exact prescribed-current continuation
inside its frozen nonclipping radius-0.02 domain and permits evidence-bound
exact-state GEQDSK export.  It is not a claim of arbitrary PF-current response,
arbitrary shape, high-resolution stability, or direct X-point q integration.

## Accepted implementation

`4c2cb5ea968a6c5c8383a582ca64ad94fb651c31` received detached repair re-review.
The final acceptance documentation follows it in this task record.

## Acceptance evidence

- M6 passed report SHA-256:
  `9ad147e81afbf1f0f994812791c5590750befd577a6458d310adeb9c09eecea2`.
- Local-only and export-enabled certificates are separately content-addressed.
- Exact GEQDSK nonzero endpoint has passed FreeQDSK and eqdsk direct-reader and
  third-party-writer checks with COCOS 3 and R-fastest PSIRZ.
- Detached re-review reports `18 passed in 64.86s`; attack F010 is blocked.
- Original raw checksum manifest and Stage-2.5 canonical gfile remain frozen.

## Frozen boundaries

- COCOS 3, `psi=Phi_p/(2*pi)`, all signed-current/profile conventions and no
  extra `2*pi` remain unchanged.
- Qualified configuration: production 129 by 131 grid, tested convergence
  envelope, radius-0.02 group ellipsoid, canonical symmetric branch.
- 257 by 261 nonlinear plateau, asymmetric/non-unit bridge failures, and q at
  the X-point boundary remain explicit limitations.

## Successor

M7 must specify and validate the local PF-current response/continuation API
before browser-portable core, UI, deployment or a wider operating range begins.
