# Current handoff

## Current milestone

M8 `OFL-KERNEL-001`—the transport-neutral Python Kernel facade and v1 product
contract—is acceptance-tested after detached adversarial review and repair of
F001–F009.  M9 local API/worker/SQLite/artifact/container service is next and
has not started.  No website or browser scientific implementation exists.

## Branch and refs

- Current branch: `codex/kernel-facade-contracts-m8`.
- Accepted predecessor: `single-python-kernel-architecture-accepted`
  (`d3036652e899f5a4c696bdc76090d8b22bc3f9ac`).
- Specification: `14c38d1e9cdfa35226beda7c436f787902e418b9`.
- Reviewed implementation: `50b34e83d44a658a48e76533fbb084b40ecd9dcc`.
- Adversarial evidence: `0eb442b`.
- Repair: `41a7eb57b04453f7417df8ccf948cc03400d4149`.
- Fix/re-review evidence: `6f0263c`.
- Acceptance-tested ref: `042f3cb4e318d87ea37f0f51486af13593aa35b8`.
- Final evidence ref: recorded by the final M8 commit/tag.

## Completed

- Added the sole product-facing `solver.kernel.KernelFacade` with lazy
  capabilities, forward, frozen-source preview, qualified exact and
  evidence-bound exact-GEQDSK operations.
- Added strict v1 request parsing, duplicate/nonfinite rejection, canonical
  request SHA-256, exact version negotiation and an explicit no-guess migration
  registry.  Requests never carry a host, evidence, output or secret path.
- Added recursively immutable request/response/convention values.  Failures
  cannot expose or later acquire stale data, equilibrium truth, export truth or
  artifact descriptors.
- Added strict operation/success-discriminated JSON Schema, typed transport-only
  TypeScript unions and canonical requests/live semantic goldens.  Non-square
  arrays are `(Z,R)` and GEQDSK remains R-fastest on disk.
- Added atomic artifact bundles with canonical real parent, no overwrite,
  symlink/traversal/non-regular-file rejection, SHA/size/media descriptors,
  manifest identity, fsync and pre-rename verification.
- Preserved honest truth: preview is not equilibrium; generic forward is a
  reference equilibrium only and cannot authorize GEQDSK; exact GEQDSK requires
  the M6 certificate, qualification report and external-reader evidence.
- Added strict CLI behavior, lazy pre-preparation identity rejection and
  explicit `null` for analytically unavailable Jacobian entries only where
  `analytic_mask=false`.

## Tests

```text
Kernel contract/science/artifact/schema/CLI suite
33 passed in 86.85 s

Generated contract check
PASS: JSON Schema and transport TypeScript byte exact

Real scientific golden check
PASS: capabilities, forward, preview, exact, exact GEQDSK and named failures byte exact

Detached F001-F009 repair replay
PASS: all original and fix-time attacks blocked

Complete repository
392 passed, 1 skipped in 622.39 s

sha256sum -c --quiet reference/original_checksums.sha256
exit status 0
```

The single skip is the existing FreeGS 0.8.2 Python-3.12/NumPy-1.26
compatibility environment.  Canonical gfile SHA-256 remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Adversarial findings

- F001 resolved: request hash inputs, failure truth/data and conventions are
  recursively immutable.
- F002 resolved: runtime and schema reject strings/booleans in scientific
  numerical fields.
- F003 resolved: machine contracts discriminate all five success operations and
  failure, with strict truth/data/convention/artifact rules.
- F004 resolved: arbitrary forward cases no longer claim Stage-2.5/GEQDSK
  authorization.
- F005 resolved: CLI artifact flag and exit-code semantics match documentation.
- F006 resolved: wrong certificate/anchor is rejected before expensive science.
- F007 resolved: artifact paths reject symlinked/noncanonical parents.
- F008 resolved: empty/orphan manifests cannot validate.
- F009 resolved: masked unavailable analytic Jacobian cells use JSON null; all
  other NaN/Infinity remains fatal.

## Known limitations and release blockers

- Exact-X GEQDSK Q remains the documented last-strictly-interior hold.
- Exact changed-current support remains the symmetric 129 by 131 branch inside
  the frozen radius-0.02 current ellipsoid.
- `KernelFacade` is synchronous and not declared thread-safe; M9 must serialize
  a prepared facade per worker and supervise exact work in a disposable child.
- The desktop/Tunnel will be one availability domain; Pages must truthfully show
  compute offline when the origin is unavailable.
- Production still requires implemented authentication, bounded jobs, atomic DB
  publication, containers, an off-host backup target and an executed restore/
  secret-rotation drill.

## Do not change

- Original POP sources/data, checksum manifest, accepted reference outputs and
  canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, qualified domain, preview/equilibrium labels or failure semantics.
- The single Python scientific-Kernel decision without a reviewed ADR.
- Secret values: never print, commit, log, embed in browser assets or include in
  downloaded cases.

## Next action

Start M9 as a new task/branch from the accepted M8 ref:

1. specify the service/API/job/SQLite/artifact/auth contract before code;
2. keep all science behind `KernelFacade` and run exact work in disposable,
   deadline-supervised child processes;
3. implement synchronous capability/preview and idempotent queued exact/GEQDSK
   operations with queue depth 4, per-owner nonterminal limit 2 and one worker;
4. implement secure host-only session/CSRF/CORS/proxy handling and no secret
   leakage;
5. implement SQLite WAL state, atomic result publication, recovery/migrations,
   Docker Compose least privilege and no public origin port;
6. perform detached API/security/concurrency/crash/recovery review and repair.

Do not start M10 visual design or any browser implementation inside M9.
