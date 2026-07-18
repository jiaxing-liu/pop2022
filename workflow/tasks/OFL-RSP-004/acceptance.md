# OFL-RSP-004 — acceptance

## Decision

**PASS_WITH_LIMITATIONS** at accepted repository ref
`474e32db6da556b5e0989a9a7df0e1fbb4036d1e`.

Both Explorer modes now support bounded PF-topology add/remove and materially
wider prescribed-current exploration through the sole server-side Python
Kernel.  The radius-`0.02` qualified path remains unchanged; wider successful
states are labelled `experimental_unqualified`, and nonlinear failure remains
atomic.  All six adversarial findings are resolved and none is waived.

## Accepted behavior

- Users may choose complete mirrored pairs or independent filaments, with 2–16
  current groups and at most 32 filaments.  Add/remove updates the validated
  matching-point minimum and the R-Z plot in both Target Shape Design and PF
  Current Response.
- The slider half-range is at least
  `max(10*scale_hat, 0.1*abs(I0_hat), 0.01)`; typed normalized current changes
  remain bounded by `abs(delta_I_hat)<=1000`.
- `tau<=0.02` retains the qualified exact certificate.  `0.02<tau<=1` is an
  experimental exact solve, and `tau>1` is visibly high-risk exploration.
- Custom topology first solves a topology-bound forward baseline.  Exact
  continuation publishes only a request/case/topology/state-bound result and
  verified artifact bundle; failure cannot reuse an older result.
- Qualified production GEQDSK eligibility is unchanged.  Experimental GEQDSK
  remains explicitly non-production and uses its separate artifact path.

## Acceptance evidence

| Gate | Evidence |
|---|---|
| Complete Python repository | 642 passed, 1 inherited FreeGS environment skip in 1364.63 s |
| Web unit/build | 89 passed; 617/617 English/Chinese keys; production build and eager performance budget passed |
| Local Chromium | 58 passed in 2.2 min, including both topology families and both Explorer modes |
| Detached final re-review | 47 artifact/database/backup tests passed in 12.00 s from detached `651b153` worktree |
| Browser semantic parity | regenerated Kernel-1.2.0 corpus; 8 responses / 887 semantic leaves passed; detached version-binding regressions 2/2 passed |
| Production assets/API | 46 remote files matched bundle `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`; service 1.4.0; Kernel 1.2.0 |
| Production protocol | login, preview, qualified exact GEQDSK and all eight artifact bytes passed in 82.83 s |
| Production Chromium | 4 applicable passed, 2 mode-specific skipped in 294.94 s; real response and target Kernel journeys completed |
| Production containers | 24/24 topology/security checks; no host API port; one networkless worker |
| Backup/restore | verified 661-file backup `pre-rsp004-20260718T091020Z`; isolated fresh-root restore and exact smoke passed in 76.95 s |
| Historical data migration | all 42 referenced historical artifact bundles passed the new-version integrity audit; schema 4 readiness passed |
| Original and accepted science | all 3,618 checksums passed; one-Python-Kernel guard passed |
| Canonical GEQDSK | unchanged SHA-256 `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

The inherited FreeGS skip is its documented Python 3.12/NumPy 1.26
environment requirement.  The accepted independent physics and GEQDSK
evidence does not depend on that optional comparison.

## Adversarial repairs accepted

1. Dynamic results are independently bound to the admitted case ID, canonical
   case-input hash and ordered current groups before publication.
2. A real added independent filament proves a full-rank `100 x 15` forward
   solve and strict fail-atomic nonlinear nonconvergence; mirrored topology
   proves the successful experimental-exact path.
3. Experimental exact success requires a fresh, nonempty verified artifact
   destination.
4. Historical Kernel 1.0/1.1/1.2 bundles verify against their recorded version,
   and backup copies each content-addressed bundle exactly once even when
   multiple jobs reference it.
5. A detected immutable-cache collision was not accepted or hidden.  Web
   1.3.1 rotates the asset namespace; preview and production bytes were then
   independently requalified before browser acceptance.
6. The browser parity generator and JavaScript semantic projection now bind to
   the current Kernel version and include the Kernel-1.2.0 forward response
   baseline. A regenerated corpus passes all eight responses and 887 leaves.

## Frozen release identities

- production origin: `https://equilibrium.openfusionlab.com`;
- API origin: `https://api.openfusionlab.com`;
- production Pages deployment: `https://69e67fc3.openfusionlab.pages.dev`;
- Pages bundle: `58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135`;
- web version: 1.3.1;
- service image: `openfusionlab-equilibrium-service:1.4.0-rsp004-r2`;
- image ID: `sha256:6d4efb0976c2351fde2ea9876987918db6813d3a22a4772dfaaab3d0ca539331`;
- service build ref: `c3b43443ca716229bb22803a7520205a8881f3ec`;
- service version: 1.4.0;
- Kernel version: 1.2.0;
- database schema: 4.

## Accepted limitations

1. The independent asymmetric added-filament forward solve is full rank, but
   its tested zero-delta experimental continuation does not meet the unchanged
   400-iteration nonlinear convergence gate.  It returns
   `nonlinear_not_converged` with no stale data or artifact.  This is an honest
   experimental limitation, not a reason to loosen physics tolerances.
2. Target-design and experimental-response gfiles remain experimental research
   exports with `production_ready=false`; they are not general free-boundary
   certificates.
3. The campus desktop, local disk and single exact worker remain one
   availability/capacity domain.  Independent off-host backup and public
   capacity/abuse qualification remain M15 work.
4. Exact-X QPSI retains the documented last-strictly-interior endpoint hold.

## Scope confirmation

No equation, source, sign, COCOS, normalization, `2*pi`, PF-current direction,
Q policy, original POP source, accepted reference output or canonical gfile
changed.  No registration, browser/TypeScript/WASM scientific Kernel, reverse
LCFS, broader free-boundary model or M15 implementation was introduced.  The
task stops at this accepted release.
