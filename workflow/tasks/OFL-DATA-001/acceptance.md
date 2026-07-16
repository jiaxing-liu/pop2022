# OFL-DATA-001 — acceptance

## Decision

**PASS.** Accepted implementation ref:
`f17a9f437e9b4d6e906b316773e50191c8a51db7`.

All four initial Major findings were repaired and replayed in a fresh detached
worktree. No Critical, Major or Minor finding remains open. M12 changes browser
transport/local-data integrity only; frozen physics, Python Kernel, COCOS 3,
normalization, source data and scientific outputs are unchanged.

## Accepted capabilities

- owner-scoped, server-reverified Kernel manifest retrieval;
- bounded path/media/length/SHA-256 verified individual downloads;
- deterministic complete ZIP with unchanged Kernel artifact bytes;
- strict versioned case JSON import/export labelled not recomputed;
- capped non-secret IndexedDB v1 history with load/delete/clear;
- explicit same-state exact-GEQDSK recomputation using the repository-accepted
  physical preset;
- presentation-only SVG/PNG exports and truthful progress/failure/cancellation.

## Acceptance evidence

| Check | Result |
|---|---|
| complete Python repository | 455 passed, 1 inherited FreeGS environment skip in 631.19 s |
| browser unit/regression | 63 passed across 13 files |
| production web build | passed contracts, TypeScript, Vite and strict CSP; 680.23 kB minified / 134.55 kB gzip initial JS |
| complete pinned Chromium suite | 41 passed in 1.1 minutes, no skips |
| detached repair re-review | 67 formal/attack tests, 12 service attacks and 8 M12 browser workflows passed |
| original sources | all 3,618 checksum entries passed |
| canonical gfile | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` unchanged |
| architecture | one authoritative Python scientific Kernel; browser rewrite false; exact worker concurrency one |
| dependency audit | zero known production or development vulnerabilities |

The single repository skip is the pre-existing FreeGS 0.8.2 critical-point
comparison bound to Python 3.12/NumPy 1.26; it is not an M12 failure.

## Accepted limitations and next gate

- The service authenticates `result_sha256` against the original Python
  canonical result BLOB. The browser does not claim to reproduce that hash from
  JavaScript reserialization because numeric spellings are not byte-identical.
- Imported record hashes prove integrity, not authorship or server authority.
- The initial JavaScript chunk warning is an explicit M13 route/code-splitting
  and measured-performance item.
- Firefox, WebKit, real-service golden parity and deployment are M13/M14 scope.
- The inherited exact-X QPSI last-interior hold remains documented.

M12 is frozen. Proceed to M13 browser qualification; do not introduce a browser
scientific Kernel.
