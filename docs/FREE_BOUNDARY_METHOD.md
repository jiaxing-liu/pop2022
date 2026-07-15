# Exact constrained free-boundary method (M5)

## Status and model identity

M5 implements the dimensionless reference model
`solovev_free_boundary_fixed_ip_paxis`. A converged state is a self-consistent
static Grad–Shafranov equilibrium, not the M4 frozen-source preview. Until M6,
every state remains `experimental_unqualified`,
`exact_geqdsk_qualified=false`, and `geqdsk_export_allowed=false`.

The implementation preserves the frozen Stage 2.5 conventions:

- right-handed `(R,phi,Z)` coordinates and COCOS 3;
- `psi=R A_phi=Phi_p/(2*pi)`;
- `B_R=-psi_Z/R`, `B_Z=psi_R/R`, with no additional `2*pi`;
- `-p'=a`, `-F F'=b`, `J_phi=-aR-b/R`;
- `(NZ,NR)` field order and `I_hat=mu0 I/(B_ref R_ref)`.

## Physical closure

Away from PF filaments,

```text
Delta* psi_p = (a R^2 + b) chi_Omega,
Delta* = d2/dR2 - (1/R)d/dR + d2/dZ2,
psi_total = psi_p + sum_k I_k G_k.
```

`Omega` is the axis-connected core bounded by the first physical limiting
saddle. The branch preserves two quantities from the analytic start:

```text
Ip_hat    = integral_Omega (-a R - b/R) dR dZ,
paxis_hat = pb_hat + a (psi_b - psi_a).
```

For positive `Delta_psi=psi_b-psi_a`,

```text
a = (paxis_hat-pb_hat)/Delta_psi,
b = (-Ip_hat-a M_R)/M_1/R,
M_R   = integral_Omega R dR dZ,
M_1/R = integral_Omega (1/R) dR dZ.
```

The executable request must explicitly provide the `profile` object; no library
or CLI defaults are permitted. The canonical values are
`paxis_hat=0.00012338151786210893`, `pb_hat=0`, and positive boundary
`F_hat=1`. Negative `F^2`, zero/reversed flux span, a missing
core, or ambiguous topology is a named failure; values are never clipped.

## Continuum current invariant

The legacy `100x100` source sum is provenance only. M5 independently computes
the analytic-anchor current by (A) polar LCFS roots with radial Gauss integration
of `J_phi`, and (B) a Green-theorem line integral with implicit analytic boundary
derivatives. Each path and their mutual difference must converge within `1e-6`
relative. The accepted value is

```text
Ip_hat = -0.0013928392334833437.
```

## Discretization and free-space boundary

The production grid is non-square: `NR=129`, `NZ=131` on
`R=[0.82,1.18]`, `Z=[-0.18,0.18]`. A reusable sparse second-order Dirichlet
operator discretizes `Delta*`; polynomial/log manufactured solutions and a
separate fourth-order residual establish rectangular-grid convergence.

The outer box is not a conducting wall. At every boundary node,

```text
psi_p(x_b) = integral_Omega G(x_b;x') J_phi(x') dR' dZ'.
```

Only boundary-node-by-source-cell Green responses are cached. Cache values are
checked against direct chunked evaluation. The physical boundary gate instead
uses an independently arranged Carlson-elliptic implementation (`elliprf` and
`elliprd`, with a separately derived small-parameter limit), so a shared-kernel
mutation cannot make production and oracle agree while both are wrong.

Cell current mass is conservatively projected to the nodal PDE right-hand side;
reintegrating that actual nodal source recovers the prescribed signed current.
Accepted states also gate cut-cell current and an independent Green-theorem
boundary-moment current, rather than testing only an algebraically constrained
intermediate array.

Each radial cut cell is split at every LCFS polygon-vertex R coordinate before
Gauss integration. This avoids integrating across changes in the piecewise
intersection formula. Area, `R`, `1/R`, and weighted-current cells are explicit.
If and only if the input independently passes a strict exact Z-reflection test,
source moments are reflected and averaged; asymmetric inputs are untouched.

## Topology and nonlinear solve

Every map performs a whole-grid stationary-point search, Hessian classification,
tracked axis/X association, lower-saddle rejection, axis-connected ray roots,
direct LCFS flux checks, and a four-cell box-margin gate.

Plain Picard iteration exposes an unstable mode, so M5 uses Type-II Anderson
acceleration with depth six. The raw fixed-point residual is always recorded;
proposals are limited to `0.05` of the flux span, must pass topology before use,
and retain a damped-Picard rollback. Residual growth is rejectable. Final PDE,
Green, current, pressure, LCFS, support, profile, and domain checks participate
in termination rather than becoming warnings.

The hardened canonical anchor converges in 15 maps. Hard limits are `1e-8` for
nonlinear/PDE/physical-boundary/current/pressure, `1e-10` for cache agreement,
`1e-6` for LCFS flux, and `1e-3` for support area.

## Anchor bridge

At unchanged Stage 2 PF currents, M5 builds `free_boundary_anchor` and compares
it with `forward_matched_anchor` after gauge alignment. Frozen limits are axis/X
`2e-3`, LCFS distance `3e-3`, LCFS area `1e-2`, common-core field/span `1e-2`,
and relative `a,b` change `2e-2`. The candidate exact anchor ID after adversarial
repair is
`e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
The content address binds the complete physical state, grid, source arrays,
closure, boundary, coil groups, forward identity and exact-anchor lineage.

## Continuation and failure truth

Nonzero current requests use secant prediction, exact correction, an explicit
per-run maximum path step (normally `1/8`), rollback and halving to `1/1024`.
Refinement and recovery qualification cap every attempted step at `1/16`; the
controller may not regrow beyond that cap. A zero path returns the immutable
anchor object only after solver/grid/forward/exact-anchor compatibility checks.
Successful continuation requires exact completion (`s=1`) and requested/final
current identity. Failures contain progress, attempted currents, last accepted
ID, stable status and finite-safe errors but no field/source/LCFS arrays.

M5 executes positive, negative, combined, refined-combined, and return-to-anchor
paths. These demonstrate the algorithm but do not establish a public supported
current domain. External qualification and exact changed-current GEQDSK are M6.
