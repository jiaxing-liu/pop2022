# Q profile method

## Definition and sign convention

The project defines signed safety factor as the derivative of signed toroidal
flux with respect to total poloidal flux,

\[
q=\frac{d\Phi_t}{d\Phi_p},\qquad \Phi_p=2\pi\psi,
\]

where positive toroidal flux points along `+e_phi` and every geometric poloidal
curve is canonicalized counter-clockwise in the plotted `(R,Z)` plane. Let

\[
s_\psi=\operatorname{sign}(\psi_b-\psi_a).
\]

For the nested family between the magnetic axis and LCFS, the coarea formula and
`B_phi=F/R` give

\[
q(\psi)=\frac{s_\psi}{2\pi}
\oint_{C_\psi}\frac{F(\psi)}{R\lvert\nabla\psi\rvert}\,dl_p.
\]

The commonly quoted expression without `s_psi` assumes that psi increases from
axis to boundary. All supplied forward cases have that orientation, but the
implementation also handles a maximum-axis/decreasing-flux equilibrium. Under
this convention

\[
\operatorname{sign}(q)=s_\psi\operatorname{sign}(F)
\]

provided F does not cross zero. This sign is computed, not imposed after the
integral.

## The single 2*pi factor

The factor in q comes from differentiating with respect to total poloidal flux
`Phi_p=2*pi*psi`. The field representation already uses psi in Wb/rad and does
not add another factor. In normalized variables,

\[
F=R_{ref}B_{ref}\hat F,\quad dl=R_{ref}d\hat l,\quad
R=R_{ref}\hat R,\quad
\lvert\nabla\psi\rvert=R_{ref}B_{ref}
\lvert\hat\nabla\hat\psi\rvert,
\]

so every physical scale cancels:

\[
q=\frac{s_\psi}{2\pi}
\oint\frac{\hat F}{\hat R\lvert\hat\nabla\hat\psi\rvert}
d\hat l.
\]

A manufactured circular equilibrium has the analytic value

\[
q(r)=\frac{s_\psi F}{c\sqrt{R_a^2-r^2}}
\]

for `psi=c[(R-Ra)^2+Z^2]/2`. The test distinguishes this from a result with one
extra `2*pi` division.

## Magnetic-axis limit

Near a definite stationary axis,

\[
\psi-\psi_a=\frac12\mathbf x^T H\mathbf x+O(|\mathbf x|^3).
\]

Using

\[
\oint\frac{dl}{|H\mathbf x|}=\frac{2\pi}{\sqrt{\det H}}
\]

on the limiting ellipse gives

\[
q_a=\frac{s_\psi F_a}{R_a\sqrt{\det H}}.
\]

The Hessian must be definite, and the sign of its trace must agree with
`s_psi`. A saddle/degenerate point or inconsistent orientation is fatal. This
formula avoids attempting a contour or dividing by a vanishing gradient at the
axis.

## Primary interior-surface method

For every GEQDSK flux-grid point except the axis and boundary:

1. solve `psi(R,Z)=psi_level` independently along uniformly spaced rays from
   the magnetic axis;
2. canonicalize the resulting closed curve counter-clockwise;
3. apply Gauss-Legendre quadrature on every curve segment;
4. evaluate analytic Solov'ev `psi_R` and `psi_Z` at the quadrature nodes;
5. integrate the normalized arclength formula above;
6. reject a nonfinite value or a gradient below the explicit threshold.

The root count, bracket samples, segment order, gradient floor, and tolerances
are all explicit `q_profile` configuration fields.

## Independent field-line formulation

On the same oriented curve the field-line equations provide a separately
arranged integrand. For a poloidal displacement `d l_p`, define

\[
\mathbf B_p=(-\psi_Z/R,\psi_R/R),\qquad
d\lambda=\frac{d\mathbf l_p\cdot\mathbf B_p}{|\mathbf B_p|^2}.
\]

Because `R dphi = B_phi d lambda`,

\[
d\phi=\frac{F}{R^2}d\lambda,qquad
q=\frac{1}{2\pi}\oint d\phi.
\]

This route uses signed vector projection instead of arclength magnitude and
automatically recovers `s_psi`. Its result is compared with the primary formula
on every direct surface.

## Independent geometry method

At configured interior fractions, Matplotlib marching contours are extracted
from the analytic rectangular grid. Candidate selection requires closure, axis
containment, and direct flux agreement; it never chooses the first or longest
segment. The selected curve is resampled and evaluated using both q integrands.
Ray/marching q and bidirectional curve distances are recorded.

This provides two independent geometry constructions (ray roots and marching
contours) and two independently arranged q integrands (arclength and field-line
advance).

## LCFS/X-point treatment

The exact separatrix contains a saddle where `|grad psi|=0`; its q integral is
singular and is never evaluated directly. `QPSI[-1]` uses the explicitly selected
method:

- `hold_last_valid`: repeat the last strictly interior q;
- `linear_last_n`: fit configured interior points and extrapolate to the boundary.

The method and last directly integrated index are serialized. Neither option is
presented as the mathematical q at the X point. No zero or invented placeholder
array is permitted.

## Validation evidence

The symmetric paper case with 17 flux points, positive F branch, and
`s_psi=+1` gives, at the highest validation resolution:

- `q_axis = 10.129329002311723`;
- last direct/boundary-held value `16.469629236248494`;
- maximum arclength-versus-field-line difference `1.66377e-4` relative;
- maximum ray-versus-marching q difference `1.95098e-5` relative;
- axis-to-first-surface difference `1.33991e-2` relative;
- maximum adjacent jump `1.00079e-1` (near the last interior surface).

The 96->192 ray scan changes QPSI by `2.64241e-3` maximum relative; the
192->384 change falls to `6.74914e-4`, a ratio of about `0.255`. With 384 rays
and 768 contour points, refining the marching grid from `101x103` to `301x303`
reduces the independent q difference from `4.92870e-4` to `1.95098e-5`.

Status: **internally validated for the symmetric reference equilibrium**. Full
GEQDSK construction will retain the boundary-approximation warning. Third-party
consumer compatibility and additional case profiles remain distinct final
Stage 2.5 checks; until those pass, the overall exported file is not labelled
production-ready merely because QPSI is finite.

## M2 independent qualification

The standalone M2 audit adds a coarea identity that is algebraically independent
of the production line-integral arrangement:

\[
q(\psi)=\frac{F}{2\pi}\frac{d}{d\psi}
\int_{\Omega(\psi)}\frac{dR\,dZ}{R}.
\]

The area derivative is evaluated on independently ray-traced neighboring
surfaces. Across normalized flux fractions 0.25, 0.50, 0.75, and 0.90, its
maximum relative difference from direct arclength integration is
`1.72127e-5`; the direct path differs from interpolated serialized QPSI by at
most `3.62510e-4`. The independent Hessian-axis value differs from the serialized
value by `2.28218e-10` relative.

Direct interior integrations at fractions 0.90 through 0.999 increase from
`15.35045` to `26.50194`. This independently confirms that the exact X-point
limit is singular. The frozen endpoint policy is therefore retained as
`hold_last_valid_strictly_interior`; M2 does not reinterpret the held number as
the mathematical separatrix q.

The qualification does not trust that policy label as prose: it reads
`boundary_extrapolation=hold_last_valid` from the physical configuration, reads
the same method and `q_last_direct_profile_index=63` from the frozen GEQDSK
summary, and verifies that serialized `QPSI[-1]` equals `QPSI[63]` for `NW=65`.
