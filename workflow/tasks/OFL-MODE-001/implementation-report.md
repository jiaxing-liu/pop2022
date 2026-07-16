# OFL-MODE-001 — implementation report

## Implemented outcome

The Explorer now exposes two explicitly different workflows without adding a
second scientific implementation:

1. **PF current response** preserves the accepted local response domain and its
   exact/preview/GEQDSK truth gates. It now lists the magnetic axis, every X
   point, and all 14 PF filament coordinates, and can switch between plasma
   detail and full-machine views.
2. **Target shape design** offers four tracked paper-case families. A compact
   editable request is reconstructed by the service from a SHA-256-bound trusted
   preset and then executed by the existing Python reference Kernel. Editable
   source, axis, X-point, midplane, and PF-filament geometry is strictly bounded;
   model family, basis, grid, solver, current topology, normalization, and
   physical conventions remain server-owned.

Target-design success is labelled `numerically_validated_forward_only` and is
never GEQDSK-qualified. Input geometry is displayed as constraints only until a
schema-valid Kernel result arrives. Failed, cancelled, stale, and mismatched
results cannot publish an equilibrium.

## Architecture boundary

- `service/design.py` is a product-validation and request-reconstruction layer;
  it contains no equilibrium equations or numerical solver.
- `service/api.py` sends reconstructed requests to `solver.reference.api` in a
  separate worker process through the pre-existing service boundary.
- The browser performs schema validation, coordinate rendering, interaction,
  and downloads only. It does not infer LCFS, solve coefficients, integrate a
  Green function, or calculate PF currents.
- Database schema v3 adds the `forward` job kind through an atomic migration
  while preserving existing jobs, artifacts, foreign keys, and triggers.

## Traceability

| Requirement | Implementation | Evidence |
|---|---|---|
| Four trusted design families | `service/design.py` | preset hash/reconstruction attacks in `tests/service/test_target_design.py` |
| One Python Kernel | service child forward dispatch | real reconstructed request compared through Kernel contract and artifact gate |
| Immutable scientific controls | strict service allowlist/reconstruction | unknown field, hash, bool, topology, symmetry, and envelope rejection tests |
| Full geometry visibility | `EquilibriumPlot.tsx`, both mode pages | coordinate/aspect/filament unit tests and Playwright assertions |
| Target editing and async truth | `TargetDesignPage.tsx`, `targetDesign.ts` | submission, cancel, stale, failure, success, and download browser tests |
| Responsive/accessibility evidence | repository design tokens and Playwright | desktop/tablet/mobile/200% reflow, axe, keyboard, touch and reduced-motion tests |
| Figma evidence | Draft `lGpKXJV786RujFreVfBMei` | current desktop `6:2`, target desktop `6:3`, target mobile `9:207` |

## Commits

- Task specification: `090bfa65d72a3627a36932c0754ffaab76dac424`
- Controlled target-design service: `ca9dcb2`
- Two-mode browser implementation: `685ffb5`
- Implementation ref for adversarial review: `685ffb5`

## Tests

| Command | Result |
|---|---|
| `python -m pytest tests/service -q` | 81 passed in 25.62 s |
| `npm run test:unit` | 14 files, 70 tests passed |
| `npm run build` | contracts, TypeScript, Vite and performance budgets passed; eager bundle 252574 B raw / 79130 B gzip |
| `npm run test:e2e` | 43 passed in 1.5 min without updating snapshots |

Playwright covers deterministic screenshots for both target-design desktop and
mobile layouts as well as the existing current-response truth-state matrix.
Representative states have no serious/critical axe violations, no horizontal
document overflow, 44 px touch targets, and a reduced-motion path.

## Baseline protection

- Frozen equations, normalization, signs, COCOS 3, Wb/rad, `2*pi`, source
  archives, accepted current domain, and canonical GEQDSK were not edited.
- Original reference directories remain untracked and untouched.
- Target-design GEQDSK is explicitly unavailable; only the already qualified
  current-response exact path retains export eligibility.

## Review handoff

Review `b4fb70d6ef23f50fe4fe66b4035445553817394c..685ffb5` from a fresh context.
Attack the client/service allowlist boundary, compact/full request identities,
schema-v2-to-v3 migration, forward truth classification, stale/cancel/failure
states, R/Z order, equal aspect, off-plasma coil visibility, signs, accessibility,
and the claim that no browser or service-layer scientific solver was introduced.
