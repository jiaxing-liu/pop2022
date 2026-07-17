# OFL-TARGET-002 — fix and re-review report

Repair range: `6b61c85` through
`225e7e9b6d711fd3d10f3edc47c54d71a138a9bb`

## Finding disposition

| Finding | Resolution | Regression evidence |
|---|---|---|
| TARGET-F001 | Successful job admission clears only the current-result revision binding. The previous result remains available solely as an explicitly labelled retained result until the new job succeeds. | Playwright solves once, resubmits the unchanged revision, requires the retained label and zero current download buttons while active, then requires the new success/download. |
| TARGET-F002 | `KernelFacade` treats forward `physical_config` as an artifact-producing export and requires a fresh out-of-band artifact directory before it can call the backend. | A backend that raises if called remains untouched; the response is `artifact_output_required` with false truth, no data, no artifacts, and no manifest. |
| TARGET-F003 | The worker derives the physical-config SHA-256 from the admitted full Kernel request. Parent validation requires coil currents for every forward result, forbids optional evidence for ordinary jobs, and requires the exact SHA plus exact three experimental paths for opted-in jobs. | Normal/opted-in real responses plus unexpected provenance, missing coil CSV, duplicate path, wrong config SHA, and missing component mutations fail at the parent response boundary. |
| TARGET-F004 | Web release assets use the semantic-version namespace and remote validation waits on attempt-unique propagation probes before touching canonical immutable keys. | Unit attacks cover fallback-then-ready propagation; the final v1.1.2 remote validator matched 34 served assets to the frozen bundle. |
| TARGET-F005 | A tracked identity certificate freezes Python's canonical digest while browser generation retains complete numerical mapping comparison. | Python recomputation and browser certificate/field mutation tests pass in a detached tree. |
| TARGET-F006 | Artifact controls and text wrappers are width-bounded and long labels wrap anywhere. | Detached desktop/mobile Chromium expands all experimental artifacts and proves document width never exceeds viewport width. |

## Tests

| Command | Result |
|---|---|
| `python -m pytest tests/service/test_target_design.py -q` | 33 passed in 293.36 s; all four ordinary and all four experimental target families completed |
| `python -m pytest tests/kernel tests/service/test_worker_and_backup.py tests/service/test_artifact_manifest.py -q` | 61 passed in 96.37 s |
| `npm run test:unit` | 15 files and 77 tests passed |
| `npm run test:e2e` | build and all 46 Chromium tests passed in 1.6 min without snapshot updates |
| detached original-attack rerun | 3 passed in 67.42 s: no-destination Kernel, normal parent mutations, asymmetric opted-in parent/external-reader path |
| detached config-identity review | 3 focused Python plus 3 browser schema/config mutation checks passed at `c4bb580` |
| detached expanded-layout review | release build plus desktop/mobile full-artifact overflow regression passed at `d4b6003` |
| final production remote validation | PASS: 34 served assets, Kernel 1.0.0 |
| final production Chromium | 4 applicable tests passed in 195.93 s, including verified coil CSV and experimental gfile downloads |
| live asymmetric gfile | FreeQDSK 0.5.2 and eqdsk 0.8.0 matched semantic fields; `NW=65`, `NH=67` |
| complete repository | 621 passed and one inherited FreeGS environment skip in 910.44 s |
| original/source and architecture guards | all 3,618 source checksums, one-Kernel guard and `git diff --check` passed |
| canonical gfile SHA-256 | unchanged `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

## Scientific impact

None. The repair changes stale-result state binding and artifact publication
validation only. It does not change a Solov'ev basis, equation, source value,
grid, normalization, sign, COCOS convention, `2*pi`, PF-current direction,
QPSI policy, accepted current domain, or any frozen GEQDSK byte.

## Detached focused re-review

The initial fix commit was checked out read-only at `/tmp/ofl-target-fix-review`.
Inspection confirmed that admission now invalidates the result revision before
polling, optional forward export fails before backend execution without a
destination, and the worker passes a canonical request-derived config identity
to the exact artifact-set validator. The three original executable attacks pass
at the fix ref. No adjacent Critical, Major, Minor, or Nit finding was found.

Separate read-only worktrees then attacked the Python/browser config identity
boundary and the expanded artifact layout. The final public journey repeated
the complete asymmetric flow against the deployed service and Pages bundle.
All six findings are resolved; no frozen science or canonical file changed.
