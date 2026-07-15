# OFL-FB-006 — acceptance

## Decision

**PASS.**  M7's qualified PF-current response product contract and workload
gate satisfy their frozen local-domain scope with zero open Critical/Major
finding.

## Accepted reference

`db0cef80ad277f25f56edac85fb073677f9c4136`.

## Acceptance evidence

- Five initial Major findings were reproduced, repaired, and independently
  repeated from detached ref `973ddf0`; repair re-review passed.
- PF1/PF2/PF4 each contain four recomputed exact endpoints, four
  identical-current preview comparisons, independently reconstructible h/h2
  derivatives, and exact successful replay against the previous artifact.
- Worst scaled h/h2 difference is `0.0443137163`, strictly below `0.05`.
- Maximum absolute preview-minus-exact model-form differences are `7.13e-6`,
  `1.44e-5`, and `2.18e-5` for PF1/PF2/PF4 respectively.
- Exact-state preview takes `0.097 s` after `0.144 s` preparation; one exact
  endpoint continuation takes `110.408 s`; exact GEQDSK build/write add
  `5.714 s` and `0.031 s`; process peak RSS is `345.5 MiB`.
- Targeted repair suite: `10 passed in 41.93 s`; detached replay:
  `10 passed in 42.90 s`; complete repository: `356 passed, 1 documented
  FreeGS environment skip in 567.69 s`.
- Original checksum manifest passed and the canonical Stage-2.5 gfile remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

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
