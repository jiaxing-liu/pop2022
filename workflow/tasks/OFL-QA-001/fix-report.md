# OFL-QA-001 — repair and re-review report

## Repair identity

- Reviewed implementation: `a39b5db` (feature implementation `92df782`).
- Repair commit: `4d130c0`.
- Scope: qualification integrity, state coverage, performance methodology and
  reproducible validation infrastructure only. No Python Kernel, physics,
  COCOS, signs, normalization, accepted domain or scientific output changed.

## Finding disposition

| Finding | Repair | Regression/evidence | Status |
|---|---|---|---|
| F001 Major | Strictly bind manifest version/kernel/operation/request and complete ordered descriptor set to response. | Original dropped-descriptor attack now exits nonzero; normal 8/858 parity passes. | resolved |
| F002 Major | Execute challenge/login in every engine and full unfiltered A/AA scans for preview, exact, invalid import, stale, warning and failure. | 15 host plus 7 WebKit repaired journeys pass. | resolved |
| F003 Major | Create a fresh browser context for every Home timing/resource sample. | Cold-context DCL/FCP remain below unchanged thresholds. | resolved |
| F004 Major | Execute exact Playwright tag plus recorded SHA-256 digest. | Digest-pinned read-only WebKit replay passes 7/7. | resolved |
| F005 Minor | Atomically publish PASS or FAIL top-level summary and exclude stale subreports not produced by completed gates. | Workflow regression forces exit 9 and verifies failed-step report and removed temp file. | resolved |

## Re-review evidence

- fresh detached live corpus: 8 entries in 65.70 s;
- browser parity: 858 semantic leaves, manifest/files and mutations passed;
- browser unit/build: 65 passed; all immutable byte budgets passed;
- workflow/service: 63 passed;
- Chromium/Firefox: 15 passed in 1.1 min;
- WebKit: 7 passed in 38.5 s, read-only repository, exact digest;
- original descriptor-removal attack: rejected as expected.

Re-review decision: **READY_FOR_ACCEPTANCE**, with zero open finding.
