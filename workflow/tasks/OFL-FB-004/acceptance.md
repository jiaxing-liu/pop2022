# OFL-FB-004 — acceptance

## Decision

PASS. M5 satisfies the exact-anchor and experimental local-continuation contract
with zero open Critical/Major finding. M5 acceptance does not create a public
current domain or authorize changed-current GEQDSK; those are explicit M6 gates.

## Accepted reference

`d27e92a242374ef4b9aceed014990586dc6f9de1`

## Acceptance evidence

- Immutable implementation `84899bce` received a detached read-only attack.
- One Critical, seven Major and one Minor findings were numerically/source
  reproduced rather than inferred from passing tests.
- Product repair `98899044` plus frozen evidence `a98141d9` resolves M5-F001–F009
  with executable regressions.
- Detached focused re-review at exact `a98141d9` reports `35 passed, 1
  deselected in 47.83 s`; all attacks are blocked and the worktree is clean.
- Complete M5 suite: `36 passed in 165.76 s`.
- Complete repository suite: `325 passed in 262.08 s`.
- Original checksum manifest passes; canonical Stage-2.5 gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Frozen M5 decisions

- Exact model ID is `solovev_free_boundary_fixed_ip_paxis`; it preserves signed
  continuum `I_p` and explicit axis pressure with explicit boundary pressure/F.
- Exact state identity binds all grids, fields, sources, closure, boundary,
  currents, groups, case, forward bridge and exact-anchor lineage.
- The actual nodal PDE source is conservative; an independent boundary-moment
  current and independent Carlson Green boundary participate in success.
- Axis/X topology, positive span, LCFS flux, support, anisotropic domain margin,
  profile and residual gates are mandatory.
- Continuation success means exact `s=1` and requested/final current equality;
  rollback failures contain no stale equilibrium arrays.
- Every M5 state remains `experimental_unqualified`, exact-GEQDSK-forbidden and
  outside a public supported range until M6.

## Successor

M6 is active. It must freeze the supported current domain across mesh/box/path/
topology cases, execute an independent maintained solver comparison, and pass a
separate changed-current SI/profile/Q/COCOS/PSIRZ/two-reader GEQDSK gate before
M7 may expose a stable product contract.
