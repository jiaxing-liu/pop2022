# OFL-FB-006 — acceptance

## Decision

Pending detached repair re-review and final test evidence.

## Accepted reference

Pending.

## Acceptance evidence

- All five Major findings from the implementation review must be resolved and
  their original attacks repeated from a detached read-only worktree.
- PF1/PF2/PF4 artifacts must contain four recomputed exact endpoints, four
  identical-current preview comparisons, independently reconstructible h/h2
  derivatives, and successful full-replay evidence.
- The compute budget must measure the exact-state preview and exact GEQDSK
  build/write, record dependencies, and preserve non-equilibrium preview truth
  flags.
- Targeted, M7 aggregate, and complete repository suites must pass.
- Original checksum sources and the canonical Stage-2.5 gfile must remain
  byte-frozen.

## Frozen M7 decisions

- Exact responses are confined to the accepted M6 radius-0.02 ellipsoid and
  fixed-Ip/fixed-paxis closure.
- `h=0.01`, `h/2=0.005`; every scaled h/h2 difference must be strictly below
  0.05.
- Preview/exact comparison means `preview - exact` at identical currents and is
  named `model_form_difference`.
- Frozen-source preview always remains non-equilibrium and GEQDSK-forbidden.
- The first web release uses the single Python scientific kernel on the local
  containerized server; no scientific TypeScript/WebAssembly duplicate is
  authorized.

## Scope boundary

M7 does not widen the qualified current domain, add new equilibrium physics,
implement a browser/API/container, or change COCOS, signs, normalization,
`2*pi`, QPSI, GEQDSK ordering or any accepted raw/reference artifact.

## Successor

After acceptance, the next task is an architecture decision record and roadmap
repair for the single Python kernel plus local containerized API/worker/storage
behind Cloudflare Pages/DNS/Tunnel.  Product implementation may begin only from
that updated plan.
