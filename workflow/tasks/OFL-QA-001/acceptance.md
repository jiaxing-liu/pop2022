# OFL-QA-001 — acceptance

## Decision

**PASS.** Accepted repair ref:
`4d130c0`.

The complete one-command gate passed 12/12 layers after detached adversarial
repair. All four Major and one Minor findings were replayed and resolved; no
Critical, Major or Minor finding remains open. M13 changes browser transport,
validation, loading and qualification only. Frozen physics, Python Kernel,
COCOS 3, signs, normalization, current domain, original data and accepted
scientific outputs are unchanged.

## Accepted capabilities

- eight-response live Python-to-browser semantic parity over 858 leaves, strict
  signed artifact-manifest/response descriptor binding and realistic COCOS,
  sign and R/Z mutation failure;
- actual service/job/storage boundary plus FreeQDSK and eqdsk compatibility;
- same core user journeys in pinned Chromium, Firefox and digest-pinned WebKit;
- full A/AA axe checks across public, preview, exact, warning, stale, invalid
  import and failure states, plus login, keyboard, touch, reduced motion and
  200-percent-equivalent reflow;
- inspected engine-specific desktop/mobile visuals and retained strict Chromium
  truth-state matrix;
- route-split public client with immutable byte, cold-context timing,
  interaction, cancellation, local-data and heap budgets;
- atomic machine-readable PASS/FAIL release summary.

## Acceptance evidence

| Gate | Final result |
|---|---|
| `python scripts/run_browser_qualification.py` | PASS, 12/12 gates |
| live Kernel/browser parity | 8 responses, 858 semantic leaves, bundles and mutations passed |
| browser unit | 65 passed |
| build | eager JS 251,570 B raw / 78,969 B gzip; all byte budgets passed |
| strict Chromium | 41 passed in 1.4 min |
| Chromium/Firefox qualification | 15 passed in 1.1 min |
| digest-pinned WebKit | 7 passed in 38.4 s; repository read-only |
| service / independent GEQDSK | 62 / 13 passed |
| complete Python repository | 456 passed, 1 inherited FreeGS environment skip in 618.51 s |
| original sources | all 3,618 checksum entries passed |
| canonical gfile | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` unchanged |
| architecture | one Python Kernel true; browser scientific rewrite false; exact concurrency 1 |

Final cold-context/runtime measurements were DCL p95 47.5 ms, FCP p95 152 ms,
preview dispatch p95 200.82 ms, response-to-visible p95 16.02 ms, exact
admission 81.46 ms, cancellation 353.51 ms and workflow heap growth 2.74 MiB.
All remain below the pre-frozen thresholds.

The single skip is the inherited FreeGS 0.8.2 critical-point comparison bound
to Python 3.12/NumPy 1.26; it is unrelated to M13.

## Accepted limitations and next gate

- Kernel v1 still qualifies one interactive case and a bounded local current
  domain; this is not an unrestricted free-boundary solver.
- Imported record hashes prove integrity, not server authorization.
- Exact-X GEQDSK Q remains the documented last-interior hold.
- The campus desktop and one exact worker remain one availability/capacity
  domain.
- Automated axe is evidence, not a claim of complete WCAG conformance.
- No Cloudflare resource, DNS record, Tunnel, production secret or deployment
  was touched in M13.

M13 is frozen. M14 may now deploy the already accepted static site and the same
containerized Python Kernel/service boundary; it must not add a second Kernel.
