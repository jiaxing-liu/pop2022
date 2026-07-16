# OFL-MODE-001 — adversarial repair report

Repair commit: `2209abe`

## Finding disposition

| Finding | Resolution | Regression evidence |
|---|---|---|
| MODE-F001 | `targetTruthFor` receives the current result, makes `success_with_warnings`/nonempty warnings warning-dominant, and the result rail lists every warning. | Vitest warning precedence; Playwright warning banner and diagnostic list. |
| MODE-F002 | Target artifact downloads use `verifyArtifactDownload` before `saveBlob`; a separate artifact error never invalidates a valid equilibrium. | Playwright sends same-length wrong-SHA bytes and requires a visible integrity failure. |
| MODE-F003 | The service inspects `operation` only for a mapping root, then delegates all malformed roots to the Kernel contract parser. | API attacks with array, string, number and null all return bounded 422 `invalid_request`. |
| MODE-F004 | The service accepts only `success` with no warnings or `success_with_warnings` with at least one warning. | Mutations for `failed_numerics`, hidden warning, and empty warning status are rejected before artifact installation. |
| MODE-F005 | The input preview receives the parsed capability envelope and exposes exact SVG data coordinates. | Vitest changes all four envelope bounds and checks rendered geometry. |

## Tests

| Command | Result |
|---|---|
| `python -m pytest tests/service/test_target_design.py tests/service/test_database.py -q` | 33 passed in 16.35 s |
| `python -m pytest tests/service -q` | 85 passed in 28.61 s |
| `npm run test:unit` | 14 files, 72 tests passed |
| `npm run build` | production build/contracts/performance budget passed; 252604 B raw / 79138 B gzip eager bytes |
| `npm run test:e2e -- --grep target` | 5 passed in 9.0 s |
| `npm run test:e2e` | 45 passed in 1.6 min without snapshot updates |
| `python3 scripts/check_single_kernel_architecture.py` | pass; browser scientific rewrite false, Kernel count one |
| `sha256sum -c --quiet reference/original_checksums.sha256` | exit 0; all original sources unchanged |
| `sha256sum output/symmetric_baseline/gfile` | unchanged `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

## Scientific impact

None. The repair changes transport validation, presentation, artifact download
integrity, and capability-driven drawing only. It does not change a basis,
equation, grid, source value, normalization, sign, COCOS convention, `2*pi`, PF
current direction, accepted current domain, or GEQDSK byte.

## Re-review handoff

Re-review `685ffb5..2209abe`, rerun each mutation above, verify warning state does
not revoke equilibrium truth, and confirm that no repair path introduces a
browser-side scientific fallback.
