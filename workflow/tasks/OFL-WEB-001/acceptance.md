# OFL-WEB-001 — acceptance

## Decision

PASS. M11 delivers the production static public site and authenticated
API-driven Equilibrium Explorer with one Python scientific Kernel, zero open
Critical/Major/Minor review finding and no accepted limitation.

## Accepted reference

`70088e5d9857ac1b37ccd317418ec7417a68178a`

## Acceptance evidence

- Initial implementation `418b3e1` received a detached adversarial review that
  reproduced three Major and two Minor issues rather than relying on the
  implementation report.
- Repair `e620b8d` recomputes/fixes the accepted capability identity, binds
  preview and exact results to full request/result identities, preserves stable
  error codes, corrects preview/exact identity labels and freezes the complete
  four-viewport truth-state visual matrix.
- Fresh detached re-review at the exact repair ref installed the lockfile from
  scratch, rejected the original attacks, passed 24 formal unit tests (26 with
  temporary attacks), 8 focused service attacks, 33 browser tests and 120
  Kernel/service/workflow tests, then returned clean.
- The complete repository reports `445 passed, 1 skipped in 622.60 s`. The one
  skip is the inherited FreeGS 0.8.2 Python-3.12/NumPy-1.26 environment bound.
- Original-source checksums pass; canonical gfile SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- The single-Kernel architecture audit passes with no browser scientific
  implementation and exactly one exact worker.

## Frozen M11 decisions

- The complete accepted interactive capability is build-frozen and validated
  against the service's recomputed content certificate.
- Preview stays `frozen_source_preview`, `is_equilibrium=false`, and export
  blocked. Exact success alone may expose current equilibrium truth.
- Preview identity is `request_sha256`; request ID is correlation only. Exact
  identity is the Kernel state ID; job result identifiers must be SHA-256.
- Every rendered field, boundary, critical point and diagnostic is transported
  from the Python Kernel. Browser contours remain display-only.
- Signed current values are never clipped and remain inside the accepted
  seven-dimensional domain with the same representation bound as Python.
- Public routes, protected session flow, strict CSP, no credential persistence,
  structured failures, stale evidence and responsive truth hierarchy are part
  of the frozen product contract.

## Scope boundary and successor

M11 contains no scientific download, import, IndexedDB history, browser Kernel,
Cloudflare resource or deployment write. M12 is authorized next to implement
server-generated downloads, integrity-checked import and versioned local browser
history under a new specification and adversarial cycle.
