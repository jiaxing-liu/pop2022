# OFL-RSP-004 — implementation report

## Implemented outcome

Both Explorer modes now admit bounded PF topology changes. Mirrored cases add
or remove complete upper/lower pairs; independent cases add or remove one
filament/current group. The PF-current page exposes a useful local slider range
and a typed absolute safety bound, retains the frozen qualified path inside
`tau <= 0.02`, and routes larger admitted changes to a separately labelled
experimental exact solve in the same Python Kernel.

Kernel 1.2.0 publishes a topology-ordered response baseline and provides the
additive `experimental_exact` operation. Service 1.4.0 reconstructs compact
topology requests, migrates persisted jobs to schema 4 and publishes only
schema-, identity- and artifact-validated responses. Web 1.3.0 displays the
three truth tiers, dynamic coil controls, active coil positions, diagnostics
and verified experimental artifacts in English and Simplified Chinese.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| One maintained scientific Kernel | `solver/kernel/backend.py`, `service/design.py` | real dynamic forward and continuation tests; capability still reports kernel count 1 |
| Dynamic 2–16 group topology | `service/design.py`, `web/src/domain/targetDesign.ts` | Python and Vitest add/remove, mirroring, bounds, collision and transport-order tests |
| Wider truthful PF-current control | `web/src/domain/currentDomain.ts`, `web/src/explorer/ExplorerPage.tsx` | tier boundary/unit tests and Playwright slider/experimental-exact journeys |
| Frozen qualified path preserved | Kernel v1.2.0 goldens and canonical gfile | 23 Kernel contract/golden tests; unchanged canonical SHA-256 |
| Fail-closed topology/artifact identity | `service/artifacts.py`, `web/src/explorer/state.ts` | forged group, anchor, bridge, result and artifact mutations rejected |
| Responsive bilingual UI | `web/src/i18n`, Playwright snapshots | 617-message parity; 56 browser tests at desktop/tablet/mobile/reflow |

## Commits

- Base ref: `de775a63c663177d6bb5ee9acf58ccbbd57fbf4c`
- Kernel/service implementation: `536b8b4bfeff3042180fefe1074a8a7d4241e4b2`
- Complete implementation ref: `0163275788f714bbae4543ddec6c0c54f20b3dce`

## Files changed

- `solver/kernel/`, `reference/contracts/kernel/v1/`: additive Kernel contract,
  response baseline, experimental exact execution and v1.2.0 goldens.
- `service/`: topology reconstruction, experimental job admission, schema-4
  persistence and strict result/artifact publication.
- `web/src/`: bounded topology editors, wider currents, truthful tiers,
  bilingual state copy and experimental downloads.
- `tests/`, `web/tests/`: real-science, transport, state, accessibility,
  responsive, visual and failure regressions.

## Tests and reproducibility

| Command | Environment | Result | Duration/artifact hash |
|---|---|---|---|
| focused real dynamic forward and two experimental exact tests | Python 3.14 project venv | 4 passed | 179.53 s |
| Kernel schema/contract/golden suite | Python 3.14 project venv | 23 passed | 65.61 s |
| `npm run test:unit` | Node project lock, web 1.3.0 | 89 passed | 3.25 s |
| `npm run build` | Vite production build | passed | eager 3403 B raw / 1760 B gzip |
| Playwright update/review run | Chromium, local mock service | 56 passed | 2.3 min |

## Baseline/integrity checks

- Original sources: `sha256sum -c --quiet reference/original_checksums.sha256`
  passed after implementation.
- Frozen output: `output/symmetric_baseline/gfile` remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Scientific conventions: COCOS 3, `psi=Phi_p/(2*pi)`, all signs,
  normalization, q policy and no-extra-`2*pi` are unchanged.
- Dependencies: no new runtime or development package was added.

## Warnings and limitations

- Outside the frozen `tau <= 0.02` certificate, a successful state is
  `experimental_unqualified`; convergence and topology preservation are not
  promised.
- Experimental exact artifacts do not include a production-qualified GEQDSK.
- This milestone does not start M15, registration, browser science or PWSO.

## Review handoff

Review the immutable range `de775a6..0163275` against `task-spec.md`. Re-run the
commands above, mutate topology order and response provenance, and verify that
the strict exact/production-GEQDSK goldens and canonical gfile remain unchanged.
