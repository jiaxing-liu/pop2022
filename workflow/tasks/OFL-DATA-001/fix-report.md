# OFL-DATA-001 — fix and re-review report

## Repair identity

- Initial reviewed implementation: `0a8e96a3d5d58bbb2c63534a17c96aea44d98fcf`.
- Repair commit: `f17a9f437e9b4d6e906b316773e50191c8a51db7`.
- Scope: browser integrity validation, tests and one deterministic progress
  baseline only. No Python Kernel, physics, COCOS, normalization, source data,
  GEQDSK writer or canonical output changed.

## Finding disposition

| Finding | Repair | Regression | Status |
|---|---|---|---|
| F001 Major | Bind finite ordered GEQDSK deltas to `baseline + delta`, response and visible exact currents. | Request-only current mutation cannot reuse the old exact result. | resolved |
| F002 Major | Normalize secret aliases and strictly enumerate request, payload, delta-map and descriptor fields. | Re-hashed camel/snake/hyphen secrets and unknown nested fields fail import and IndexedDB save. | resolved |
| F003 Major | Reject C0/DEL in the shared canonical artifact-path guard. | NUL, newline, tab and DEL fail with traversal/reserved-path tests. | resolved |
| F004 Major | Reset polling per admitted job and retain a stable GEQDSK progress state. | Browser capture asserts progress/success bytes differ; committed hashes differ and both were inspected. | resolved |

## Repair verification

- `npm --prefix web run test:unit`: 63 passed across 13 files.
- `npm --prefix web run build`: passed contract drift, TypeScript, Vite and CSP
  checks; 680.23 kB minified initial JS / 134.55 kB gzip.
- `pytest tests/service -q`: 62 passed.
- pinned Chromium M12 data suite: 8 passed in 23.5 s.
- single-Kernel architecture: passed; one Python Kernel, no browser science.

## Isolated re-review

The repair was checked at detached HEAD `f17a9f4` after a fresh 131-package
lockfile install. Sixty-seven formal/temporary Vitest checks passed, the build
passed, all original browser attacks were rejected, 12 service storage/result
attacks passed and all eight M12 browser workflows passed. Temporary attacks
and the detached worktree were then removed. No finding remains open.

Re-review verdict: **READY_FOR_ACCEPTANCE**.
