# OFL-SCI-001 — acceptance

## Decision

**PASS_WITH_LIMITATIONS**.

The frozen Stage 1/2/2.5 forward oracle is scientifically qualified for the
documented Solov'ev fixed-boundary domain and may serve as the Python numerical
oracle for M3 and later browser parity. Every Critical/Major adversarial finding
is resolved and detached re-review passed.

## Accepted ref

`0dfb56e2ce81607fc578acbbc6f055fb3a802ad4`.

The qualified numerical fix inside that history is
`f4a9f20defe61c0fa6b397d0caca21053287df37`.

## Evidence

- standalone report has 29 computed gates including the overall verdict;
- all 32 consumed raw/format sources and four frozen/derived artifacts match
  expected SHA-256 values;
- all nine homogeneous bases, four constraint systems, critical points,
  finite-difference derivatives, four raw/ray geometries, PF targets, and five
  convergence series pass;
- elliptic/angular Green difference is `1.35e-15` relative and far-field
  angular/series difference is `2.66e-12`;
- q arclength/coarea difference is `1.73e-5`, while q rises to `26.50` at the
  0.999 interior surface;
- report regeneration is byte-identical in a relocated detached worktree;
- full detached suite: `254 passed in 58.98s`;
- original checksum manifest passes;
- canonical g-file remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Limitation

The exact separatrix crosses an X-point where the q integral is singular. The
last GEQDSK QPSI element is explicitly the held last strictly interior value,
not a finite mathematical q at the X point. GEQDSK therefore remains
`PASS_WITH_LIMITATIONS`; no zero, invented, or silently extrapolated exact-X
value is accepted.

## Scope boundary

This acceptance does not qualify a changed-PF-current equilibrium, general
free-boundary solver, browser port, UI, or deployment. It authorizes M3 to define
those changed-current physics without changing the frozen oracle conventions.
