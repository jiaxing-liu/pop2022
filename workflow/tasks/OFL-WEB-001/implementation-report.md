# OFL-WEB-001 — implementation report

## Implemented outcome

M11 delivers the production static OpenFusionLab public site and authenticated
Equilibrium Explorer. The browser obtains accepted request metadata from the
local service, validates all Kernel responses at runtime, edits the seven signed
PF-current groups inside the qualified coupled domain, renders an explicitly
non-equilibrium frozen-source preview, submits/cancels exact jobs and preserves
truth, failure, warning, identity, convention and stale-result provenance.

The implementation remains a thin client. It contains no Solov'ev basis,
Grad-Shafranov solve, Green function, PF matching, continuation, q profile, SI
conversion or GEQDSK writer. Scientific downloads, imports and history remain
disabled for M12.

## Traceability

| Requirement | Implementation | Evidence |
|---|---|---|
| Public and protected routes | `web/src/pages/`, `App.tsx`, `SiteShell.tsx` | Chromium route, login and no-script tests |
| Python-owned runtime contract | `web/scripts/sync-contracts.mjs`, generated schema/types, `api/schema.ts` | drift check, standalone Ajv validation and Python semantic-golden tests |
| Secure session adapter | `api/client.ts`, `AuthContext.tsx` | credentialed fetch, one-use login challenge, CSRF-in-memory, expiry/offline tests |
| Accepted request metadata | `service/product.py`, `/v1/capabilities` | startup drift mutations and authenticated API integration test |
| Signed coupled current domain | `domain/currentDomain.ts` | anchor, exact boundary, Python roundoff-bound and outside/no-clipping tests |
| Preview and stale rejection | reducer plus debounced `ExplorerPage.tsx` effects | delayed/reordered response, warning/failure and stale-result browser tests |
| Exact job state machine | submit/poll/cancel effects and truth banner | queue, run, cancel, timeout, interruption, failure, warning, success and bounded polling tests |
| R-Z scientific display | `EquilibriumPlot.tsx` | ten 3x5 asymmetric points, transpose mutation, equal aspect and contour-failure isolation |
| Design/accessibility | M10 tokens, production CSS/components | four target widths, keyboard/touch, axe smoke and deterministic screenshots |
| One-Kernel boundary | extended architecture checker | browser Kernel, WebAssembly, storage, dependency and CSP mutations rejected |

## Immutable implementation

- Base: `24863d581f999ecf524f5509be9c061609cca270`
- Specification: `e249b2c06a68ef110d2838fdf47000d38e0fe3fe`
- Implementation: `418b3e131bf1dc9aeed74fd34861b67dd5527d11`
- Home screenshot: `af3a993974052b825744f4d5e43e0b96fb3241184c99ccb53e855856758b7a6e`
- Desktop preview screenshot: `2ce9a1622c307fda20daa95f026701aedf1e6c60f8ff07c42f340a339ba6a012`
- Mobile preview screenshot: `b661470ca364478c27a3d369ef1d4dcc62e00bfda353f27eac6f87a336a7547b`

## Reproducible environment and dependencies

- Node.js 24.18.0, npm 12.0.1 and Python 3.14.4 in project-local environments.
- React 19.2.7, React DOM 19.2.7, React Router DOM 7.18.1, D3 contour 4.0.2
  and locally bundled Fontsource 5.2.8 runtime packages.
- Vite 8.1.4, TypeScript 7.0.2, Vitest 4.1.10, Playwright 1.61.1,
  axe-core 4.12.1 and build-time Ajv 8.20.0 development packages.
- Every direct version, source, license and scope is recorded in
  `docs/WEB_CLIENT_ARCHITECTURE.md`; exact transitive versions are frozen by
  `web/package-lock.json`.
- Both full and production-only npm audits reported zero known advisories on
  2026-07-16.

## Validation results

| Command/check | Result |
|---|---|
| `npm --prefix web run test:unit` | 22 passed across 9 files |
| `npm --prefix web run build` | passed; strict CSP policy check; 286.98 kB initial JS and 337.88 kB lazy schema chunk |
| Playwright JSON run | 27 expected/passed, 0 skipped/unexpected/flaky in 34.49 s |
| `python -m pytest tests/kernel tests/service tests/workflow -q` | 119 passed in 95.32 s |
| `python scripts/check_single_kernel_architecture.py` | passed; 22 runtime source files, six reviewed runtime dependencies, no browser Kernel |
| `python scripts/generate_kernel_contracts.py --check` | passed |
| `npm audit --omit=dev` and `npm audit` | zero known vulnerabilities |
| original source checksum manifest | passed |
| canonical gfile SHA-256 | unchanged `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| manual screenshot inspection | desktop home/Explorer and mobile Explorer hierarchy, truth and chart inspected |

The browser suite covers public routes, one-use login and failure, no credential
persistence, preview pending/success/warning/failure, delayed response ordering,
domain boundary/outside behavior, exact admission/queue/run/cancel/timeout/
interruption/failure/warning/success/stale states, API offline, capability drift,
expired session, no-script behavior, copy failure, four responsive widths,
keyboard/touch behavior, axe serious/critical smoke and deterministic images.

## Implementation-time falsification and repair

Five defects were found before the immutable review ref was created:

1. Runtime Ajv compilation required `eval` under the strict CSP. It was replaced
   by deterministic build-time standalone generation and lazy loading; CSP was
   not weakened.
2. Passing native `fetch` as an unbound method produced `Illegal invocation` in
   Chromium. The default transport now binds `globalThis`, with a regression.
3. Epsilon-only browser domain membership rejected a decimal point on the
   Python-accepted boundary. The browser now mirrors the Python eight-epsilon
   coordinate and 256-epsilon radius representation bounds, with a deliberate
   outside-point regression.
4. Exact polling had no client wall-clock stop if a service violated its own
   terminal deadline. Polling now stops after the lesser of the published and
   accepted 900-second deadline plus 30 seconds, without inferring a result.
5. Display contour exceptions could have crashed the scientific panel. They are
   now isolated so authoritative returned boundary, axis and X points remain.

Additional hardening removed test-side raw password logging, made no-script
landmarks unambiguous, separated the page H1 from truth-state H2 headings,
removed loopback HTTP from production `connect-src`, and split the schema
validator out of the initial public bundle.

## Review handoff

Review immutable commit `418b3e131bf1dc9aeed74fd34861b67dd5527d11` in a
detached worktree. Attack browser/server truth separation, schema drift,
request identity, response reordering, domain-boundary equivalence, R/Z order,
display-contour isolation, exact terminal states, retained-prior provenance,
credentials/CSRF/storage/logging, CSP/dependencies, responsive accessibility and
M10 visual hierarchy. No M12-M15 implementation is present in this ref.
