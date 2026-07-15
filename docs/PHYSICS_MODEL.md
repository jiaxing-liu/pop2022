# Physics model

## Status and authorities

This specification freezes the Stage 1 interpretation after cross-checking the
rendered POP paper, all unique Mathematica/MATLAB/Fortran sources, and stored
numerical outputs. Formula status labels mean:

- **verified**: paper and at least two independent code/data routes agree;
- **derived**: follows algebraically from verified definitions and will be tested;
- **pending external validation**: the internal SI form is tested, while
  independent GEQDSK/Q-profile compatibility remains part of Stage 2.5.

The model is a fixed-boundary, forward Solov'ev construction followed by a
filament-coil vacuum match. It is not a general free-boundary solver.

## Coordinates and flux definition

The paper uses a right-handed cylindrical system ((R,\phi,Z)), with axisymmetry
(partial_\phi=0) and (R>0). The poloidal flux function is

\[
\psi=R A_\phi=\frac{\Phi_p}{2\pi},
\]

so its SI unit is Wb/rad, as also stated by the supplied GEQDSK note. The magnetic
field is represented as

\[
\mathbf B
=\frac{1}{R}\nabla\psi\times\mathbf e_\phi
+\frac{F(\psi)}{R}\mathbf e_\phi,
\qquad F=RB_\phi,
\]

hence

\[
B_R=-\frac{1}{R}\frac{\partial\psi}{\partial Z},
\qquad
B_Z= \frac{1}{R}\frac{\partial\psi}{\partial R},
\qquad
B_\phi=\frac{F}{R}.
\]

These equations contain no additional (2\pi) when (psi) is Wb/rad. The
extra division in one reply-era post-processor is tracked as D-008 and is not an
authority. Status: **verified by dimensional field scaling and an independent SI
circular-loop vector-potential test**.

## Normalization

Let (R_{ref}>0) and (B_{ref}\ne0) be explicit physical reference values. The
paper states

\[
\hat R=\frac{R}{R_{ref}},\quad
\hat Z=\frac{Z}{R_{ref}},\quad
\hat{\mathbf B}=\frac{\mathbf B}{B_{ref}},\quad
\hat\psi=\frac{\psi}{R_{ref}^2B_{ref}},
\]

\[
\hat p=\frac{\mu_0p}{B_{ref}^2},\quad
\hat J_\phi=\frac{\mu_0R_{ref}J_\phi}{B_{ref}},\quad
\hat F=\frac{F}{R_{ref}B_{ref}}.
\]

The paper examples set the normalized magnetic-axis radius to one, but this does
not supply a physical (R_{ref}). Full SI and current-scale derivations are kept
centrally in `NORMALIZATION_TO_SI.md`; no GEQDSK export proceeds without explicit
physical scales. Status: **paper-verified and unit-tested; GEQDSK/Q-profile
external validation remains pending**.

Unless a section explicitly says SI, the rest of this model uses hats but may
omit them for readability.

## Grad-Shafranov equation

Paper Eqs. (1)-(2) give

\[
\Delta^*\psi
\equiv R\frac{\partial}{\partial R}
\left(\frac{1}{R}\frac{\partial\psi}{\partial R}\right)
+\frac{\partial^2\psi}{\partial Z^2}
=-R J_\phi,
\]

\[
R J_\phi=R^2\frac{dp}{d\psi}+F\frac{dF}{d\psi}.
\]

Equivalently,

\[
\Delta^*\psi=\psi_{RR}-\frac{1}{R}\psi_R+\psi_{ZZ}.
\]

Status: **verified** against the paper, notebook derivatives, Fortran vacuum
diagnostic, and direct symbolic application.

## Solov'ev profiles and source sign

Paper Eq. (4) and every active code path use

\[
-\frac{dp}{d\psi}=a,
\qquad
-F\frac{dF}{d\psi}=b.
\]

Therefore

\[
R J_\phi=-aR^2-b,
\qquad
J_\phi=-aR-\frac{b}{R},
\qquad
\Delta^*\psi=aR^2+b.
\]

The opposite unsigned profile example in the task text conflicts with the source
set and is resolved as D-001. Status: **verified** by paper Eq. (4), analytic
operator evaluation, Fortran `j_phi`, and the saved pressure diagnostic.

The constants (a,b) determine profile derivatives, not the absolute pressure
or (F). A physical pressure reference, F reference, F sign, and reference
surface are mandatory Stage 2.5 inputs.

## Analytic particular and homogeneous solutions

Paper Eqs. (3), (11), (13)-(15) use

\[
\psi=\psi_0+\sum_i c_i\psi_i,
\]

with

\[
\psi_0=\frac{a}{8}R^4
+\frac{b}{2}\left(R^2\ln R-\frac{R^2}{2}\right).
\]

The homogeneous basis is

\[
\begin{aligned}
\psi_1&=1,\\
\psi_2&=R^2,\\
\psi_3&=Z^2-R^2\ln R,\\
\psi_4&=R^4-4R^2Z^2,\\
\psi_5&=Z,\\
\psi_6&=R^2Z,\\
\psi_7&=Z^3-3R^2Z\ln R,\\
\psi_8&=2Z^4-9R^2Z^2-12R^2Z^2\ln R+3R^4\ln R,\\
\psi_9&=R^6-12R^4Z^2+8R^2Z^4.
\end{aligned}
\]

Each obeys (Delta^*\psi_i=0). Complete derivative tables and the notebook's
local renumbering are in `MATHEMATICA_ANALYSIS.md`. Status: **verified** across
rendered equations, active notebooks, primary MATLAB, Fortran, and symbolic
operator checks. The stale (2Z^2) copy is explicitly rejected (D-003).

## Geometric critical points

### Magnetic axis

A magnetic axis candidate satisfies

\[
\nabla\psi(R_a,Z_a)=0.
\]

It is accepted as the nested-surface center only if the Hessian is definite in
the local poloidal plane, nearby flux surfaces are closed, and it lies inside the
selected LCFS. Setting (psi(R_a,Z_a)=0) is an additive gauge choice, not a
physical constraint. Status: **constraints paper/code-verified; classification is
an added safety validation**.

### X point

An X point satisfies

\[
\nabla\psi(R_X,Z_X)=0,
\qquad
\det\nabla^2\psi(R_X,Z_X)<0.
\]

The Hessian condition classifies a saddle and prevents accepting a mislabeled
stationary extremum. In symmetric cases the even-Z basis produces paired saddles
at ((R_X,\pm Z_X)) with equal flux. In the asymmetric paper case both supplied
points are saddles but have unequal flux; the lower one is the limiting saddle
that sets the LCFS (D-007).

## Coefficient constraints

### Four-term up-down symmetry

Use (psi_1ldots\psi_4), with constraints

\[
\psi_R(R_X,Z_X)=0,quad
\psi_Z(R_X,Z_X)=0,quad
\psi_R(R_a,0)=0,quad
\psi(R_a,0)=0.
\]

Even parity supplies the lower saddle and (psi_Z(R_a,0)=0). Status:
**paper Eq. (12) and code verified**.

### Seven-term up-down asymmetry

Add (psi_5,psi_6,psi_7). Require both gradient components at the lower and
upper supplied saddles and both gradient components plus a gauge value at the
axis: seven linear constraints. Equality of the two saddle fluxes is **not** one
of them. Status: **paper Eq. (13)-(14) and active notebook verified**.

### Six-term non-unit triangularity

Use ((\psi_1,\psi_2,\psi_3,\psi_4,\psi_8,\psi_9)). Require the X-point
gradient, axis radial stationarity, and equal flux at the X, inner midplane, and
outer midplane points. The active notebook fixes that shared boundary flux to
zero; the matching code applies an additive shift so the axis is zero. The
physical solution is gauge-equivalent. Status: **paper Eq. (15), active notebook,
primary MATLAB, and Fortran verified**, with stale parameter labels D-011/D-012.

## LCFS

Let (psi_X) be the flux of the limiting saddle. The LCFS is the connected
separatrix component at

\[
\psi(R,Z)=\psi_X
\]

that encloses the magnetic axis, has the prescribed midplane crossings/geometry,
and approaches or contains the limiting X point. A contour is not accepted solely
because it is first, longest, or has the most vertices.

At an exact X point the level set crosses and marching-contour topology can be
ambiguous. Interior-offset contours may assist selection but do not redefine
(psi_X). The offset, reconstruction method, closure, orientation, X distance,
area, and maximum direct flux error are diagnostics. Status: **definition
paper-verified; robust selection is a new validated implementation**.

## Matching surface

Paper Eq. (10) defines, in the axis-zero gauge,

\[
\psi_{match}=(1-\eta)\psi_X,
\qquad \eta\to0^+.
\]

The gauge-invariant implementation is

\[
\psi_{match}=\psi_a+(1-\eta)(\psi_X-\psi_a),
\qquad 0<\eta<1.
\]

It must be a closed, simple surface strictly inside the LCFS and contain the
axis. The legacy reference uses (eta=10^{-6}). Matching points are deterministic
arc-length samples; raw MATLAB-index samples are retained only for exact legacy
regression. Status: **level paper/code-verified; gauge-invariant form derived**.

## Axisymmetric ring Green function

Paper Eqs. (8)-(9) define

\[
m=k^2=\frac{4RR'}{(R+R')^2+(Z-Z')^2+\epsilon},
\]

\[
G(R,Z;R',Z')
=\frac{1}{2\pi}\frac{\sqrt{RR'}}{\sqrt m}
\left[(2-m)K(m)-2E(m)\right].
\]

Here (K,E) are complete elliptic integrals; the displayed (K(k),E(k)) paper
notation uses modulus (k), while SciPy functions take parameter (m=k^2).
The formula is reciprocal under field/source exchange and even in (Z-Z').

The regularization (epsilon) is added to normalized squared distance for plasma
quadrature only in the original implementation. It is a numerical model parameter,
not a physical coil radius. Status: **paper/Fortran verified; SciPy argument and
limits receive independent tests**.

## Plasma and coil flux

For the plasma domain (Omega_p) enclosed by the LCFS, paper Eqs. (5)-(7) give

\[
\psi_{plasma}(R,Z)=
\iint_{\Omega_p}G(R,Z;R',Z')J_\phi(R',Z')\,dR'\,dZ',
\]

\[
\psi_{coils}(R,Z)=\sum_{i=1}^{N_c}
G(R,Z;R_{ci},Z_{ci})I_i,
\qquad
\psi_{total}=\psi_{plasma}+\psi_{coils}.
\]

No extra cylindrical (R') Jacobian appears in this Green representation; its
operator/source convention already accounts for the GS equation. In symmetric
cases one unknown can drive two mirrored filaments with equal current. In the
asymmetric case each filament is independent.

Away from plasma current and coil filaments, (Delta^*\psi_{total}=0). Inside
the plasma, (Delta^*\psi_{total}=aR^2+b). Status: **paper and Fortran verified;
component/PDE residuals independently tested**.

## PF matching problem

At fixed matching locations ((R_j,Z_j)), define unit-response matrix

\[
A_{ji}=\sum_{f\in group_i}G(R_j,Z_j;R_f,Z_f)
\]

and RHS

\[
b_j=\psi_{match}-\psi_{plasma}(R_j,Z_j).
\]

Solve

\[
A I=b
\]

directly for a suitable square system or by diagnosed least squares for
overdetermined sampling. Coil positions and grouping are fixed inputs; their
currents are the unknowns. This enforces flux continuity at finite points, not
normal-derivative continuity everywhere. Dense independent surface validation
and (eta)/point-count convergence quantify that approximation. Status:
**paper Eq. (10), Fortran matrices, and stored outputs verified**.

## Pressure and F profiles for GEQDSK

Integrating the verified derivatives from an explicit reference surface
(psi_{ref}) gives

\[
p(\psi)=p_{ref}-a(\psi-\psi_{ref}),
\]

\[
F^2(\psi)=F_{ref}^2-2b(\psi-\psi_{ref}),
\]

with an explicit branch sign for (F). These relations alone do not determine
(p_{ref}), (F_{ref}), or the branch. The exporter checks pressure policy and
(F^2\ge0) and reports profile consistency. Status: **derivative sign verified;
absolute profiles require explicit Stage 2.5 inputs**.

## Applicability

The current implementation is intended for:

- the paper's low-order Solov'ev analytic families;
- one validated magnetic axis and a specified limiting separatrix;
- fixed filament PF-coil positions and declared current-sharing groups;
- forward computation from target shape to currents and total flux;
- normalized reference studies and explicit-scale GEQDSK demonstration files.

## Explicit non-applicability

This milestone does not model or claim:

- a changed LCFS after arbitrary PF current perturbation;
- a nonlinear/free-boundary Grad-Shafranov solve;
- arbitrary pressure/current profiles;
- finite-area coil conductors, ferromagnetic structures, vessel eddy currents,
  passive structures, or a real limiter unless supplied;
- diverted configurations with multiple equally plausible limiting saddles
  without an explicit selection;
- non-axisymmetric fields;
- production GEQDSK Q profiles until the independent q checks pass;
- web, TypeScript, WebAssembly, server, database, or deployment functionality.

Any input outside these assumptions fails validation or is clearly marked
experimental; it is never silently projected into this model.

## M3 changed-PF-current extension (specification only)

The Stage 2 implementation above remains a frozen shape-to-current oracle and is
not modified. M3 defines two future models in
`PF_CURRENT_RESPONSE_MODEL.md`:

- `frozen_source_preview` superposes PF-current changes on the frozen plasma
  source, is always `is_equilibrium=false`, and cannot be GEQDSK-exported;
- `solovev_free_boundary_fixed_ip_paxis` solves a discretized free-boundary
  Grad–Shafranov problem, preserving signed total plasma current and magnetic-
  axis pressure while recomputing `a`, `b`, the source support, axis, saddles,
  LCFS, and profiles.

The exact model inherits every convention in this document. It uses a free-space
Green boundary and continuation from a qualified equilibrium. The baseline has
no limiter, so success requires a branch-connected limiting saddle. This section
is not an implementation claim; M4–M6 must implement and independently qualify
the specification before exact changed-current GEQDSK output is permitted.
