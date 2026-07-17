# OFL-TARGET-002 — implementation report

## Implemented outcome

Target-shape design now accepts the canonical JSON representation of every
trusted current topology, including the fourteen independent groups in
`asymmetric_baseline`. Group identity is an exact unique set; object insertion
order is presentation-only. The reported browser error therefore no longer
rejects a successful asymmetric Python Kernel result.

Every target result exposes the complete verified forward artifact list and a
prominent `forward/coil_currents.csv` download. A disabled-by-default option can
also attach an internally validated fixed-boundary GEQDSK, metadata and physical
component NPZ. Its complete demonstration SI configuration is tracked,
capability-published and SHA-bound to request and Kernel provenance. The result
remains `geqdsk_export_allowed=false`; metadata and UI say
`production_ready=false`.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Order-independent asymmetric identity | `web/src/domain/targetDesign.ts` | canonical/sorted/missing/extra group mutations and real all-preset Kernel runs |
| Explicit target export contract | `service/design.py`, `web/src/api/` | compact contract 1.1.0, exact config hash, capability/config mutations |
| One Python scientific implementation | optional forward `physical_config` in `solver/kernel/` | single-Kernel guard passes; browser has no GEQDSK or solver implementation |
| Generic validated GEQDSK | `solver/kernel/backend.py`, tracked target config | four real builds; non-square project checks; asymmetric FreeQDSK and eqdsk reads |
| Fail-atomic publication | Kernel artifact publisher and target failure regression | injected build failure has false truth, empty data/artifacts and no destination |
| Verified downloads | target result descriptor checks and existing API hash stream | required coil CSV, exact optional artifact set, duplicate/extra/missing/hash attacks |
| Honest product truth | `TargetDesignPage.tsx`, formats/docs | explicit scale/runtime, condition explanation and non-production warning |
| Responsive/accessibility evidence | accepted tokens, Playwright screenshots | desktop/mobile visual inspection, 46 Chromium tests including axe/reflow |

## Commits

- Base ref: `26ba7e602cfaa489c71e5613544431bad8c799ee`.
- Specification: `89b73296a72cd1fe9b2e87dbd5e0557c9ff75842`.
- Initial implementation commit: `0b3d77a`.
- Final repair/test ref: `225e7e9b6d711fd3d10f3edc47c54d71a138a9bb`.

## Files changed

- `service/design.py`: versioned compact export request, trusted config and
  Kernel request reconstruction.
- `solver/kernel/{contracts,schema,backend}.py`: optional forward physical
  config, provenance binding and generic Stage-2.5 artifact writer.
- `reference/inputs/target_design_geqdsk_physical_scale.json`: complete explicit
  `R0=1.7 m`, `B0=3.2 T`, COCOS-3 demonstration configuration.
- `web/src/api/`, `web/src/domain/targetDesign.ts`: fail-closed capability,
  request, topology, provenance and artifact validation.
- `web/src/explorer/TargetDesignPage.tsx`: opt-in control, condition-number
  explanation and prominent verified downloads.
- Python/web/browser tests, generated contracts, deterministic snapshots and
  technical documentation.

## Tests and reproducibility

Environment: CPython 3.14.4, NumPy 2.5.1, SciPy 1.18.0, FreeQDSK 0.5.2,
eqdsk 0.8.0, Node.js 24.18.0 and npm 12.0.1.

| Command | Result | Duration/evidence |
|---|---|---|
| target-design service file | 33 passed | 293.36 s |
| all four ordinary target Kernel runs | 4 passed | 57.59 s |
| all four opted-in GEQDSK runs | 4 passed | 199.95 s |
| final asymmetric GEQDSK plus both external readers | passed | 53.50 s |
| `pytest tests/kernel -q` | 34 passed | 91.35 s |
| `npm run test:unit` | 77 passed in 15 files | 3.00 s |
| `npm run test:e2e` | 46 passed | 1.7 min |
| `npm run build` | passed contracts, TypeScript, Vite and budgets | 253189 raw / 79301 gzip eager bytes |
| single-Kernel architecture guard | passed | one Python Kernel, one worker, 35 browser runtime files |

## Baseline/integrity checks

- Original sources: all 3,618 checksum entries pass; protected untracked source
  directories and PDF were not staged or modified.
- Frozen output: canonical gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Scientific conventions: COCOS 3, Wb/rad, signs, normalization, PF direction,
  `2*pi`, accepted current domain and Q boundary policy are unchanged.
- Dependency changes: none. FreeQDSK/eqdsk and Playwright were already pinned
  development/test dependencies.

## Warnings and limitations

- Target GEQDSK is a generic fixed-boundary research artifact using an explicit
  demonstration scale. It is not certificate-bound, free-boundary-qualified or
  production-ready.
- Exact-X QPSI retains the documented last-strictly-interior hold.
- `coil_currents.csv` reports normalized signed currents; the optional metadata
  contains the explicit current scale. No hidden machine scale is inferred.
- The asymmetric PF response condition number is about `1.16e10`: above the
  `1e9` warning threshold and below the `1e13` failure threshold. Rank and
  residual gates pass; conditioning is not the transport-identity bug.

## Production qualification addendum

Pages release `v1.1.2` uses a versioned asset namespace and has bundle SHA-256
`cb1efb6a0abce04edea6f2ae151220f84401bd5dac0c9e8a70e02e7df0ecce39`.
Remote validation matched 34 served assets. The final public Chromium journey
passed four applicable scenarios in 195.93 seconds, including a normal
asymmetric solve, integrity-verified coil-current CSV, opt-in gfile/metadata,
the expanded artifact list, accessibility and responsive layout. The live
gfile is non-square (`NW=65`, `NH=67`) and passed FreeQDSK 0.5.2 and eqdsk 0.8.0
semantic comparisons. Its metadata remains `production_ready=false`.

## Review handoff

Review detached implementation ref `0b3d77a` against base `26ba7e6` and
`task-spec.md`. Reconstruct the canonical-order failure, then attack set
membership, config/hash/provenance binding, optional-artifact exactness, writer
failure atomicity, COCOS/sign/`2*pi`/PSIRZ invariants, host-path leakage,
experimental-versus-production labelling, asymmetric third-party reads,
keyboard/reflow and stale-result behavior. Do not edit during the review pass.
