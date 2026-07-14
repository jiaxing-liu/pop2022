# Normalization to SI

## Frozen convention

This derivation uses the rendered POP paper, its Green-function normalization,
the core Fortran matching equations, and the supplied GEQDSK format note. The
right-handed coordinates and flux definition are

\[
\psi=R A_\phi=\frac{\Phi_p}{2\pi},\qquad
B_R=-\frac{1}{R}\frac{\partial\psi}{\partial Z},\qquad
B_Z=\frac{1}{R}\frac{\partial\psi}{\partial R}.
\]

Thus `psi` is poloidal flux per radian, in Wb/rad. GEQDSK `SIMAG`, `SIBRY`, and
`PSIRZ` use this value directly. Multiplication by `2*pi` occurs only when a user
explicitly requests total poloidal flux `Phi_p` in Wb:

\[
\Phi_p=2\pi\psi.
\]

The reply-era magnetic-field post-processor that divides a second time by
`2*pi` is inconsistent with these definitions and is not used.

## Paper scales

Let the explicit normalization inputs be a positive length
\(R_{ref}\) and positive magnetic-field magnitude \(B_{ref}\). Toroidal-field,
F-profile, and current signs are stored separately and are never folded into
the magnitude scale. The paper definitions give

\[
R=R_{ref}\hat R,\quad Z=R_{ref}\hat Z,\quad
\psi=R_{ref}^2B_{ref}\hat\psi,
\]

\[
p=\frac{B_{ref}^2}{\mu_0}\hat p,\quad
F=R_{ref}B_{ref}\hat F,\quad
J_\phi=\frac{B_{ref}}{\mu_0R_{ref}}\hat J_\phi.
\]

No physical scale can be inferred from the paper's normalized magnetic-axis
coordinate \(\hat R_a=1\). Both `reference_major_radius_m` and
`reference_magnetic_field_t` are mandatory GEQDSK configuration fields.

## Magnetic-field check

Substitution in the radial field gives

\[
-\frac{1}{R}\frac{\partial\psi}{\partial Z}
=-\frac{1}{R_{ref}\hat R}
  \frac{R_{ref}^2B_{ref}}{R_{ref}}
  \frac{\partial\hat\psi}{\partial\hat Z}
=B_{ref}\hat B_R,
\]

and identically for \(B_Z\). This both confirms the flux scale and proves that
an additional `2*pi` would produce the wrong magnetic-field magnitude. The
non-unit-scale manufactured-field test in `tests/geqdsk/test_units.py` is an
independent numerical guard.

## Current scale

The poloidal area element is
\(dR\,dZ=R_{ref}^2d\hat R\,d\hat Z\). Therefore

\[
I_p=\int J_\phi\,dR\,dZ
=\frac{B_{ref}R_{ref}}{\mu_0}
 \int\hat J_\phi\,d\hat R\,d\hat Z.
\]

The same scale applies to each filament current. Substitution into the physical
circular-loop Green function leaves the normalized paper kernel, including its
single `1/(2*pi)` factor; no second factor belongs in the current conversion.

## Solov'ev profile derivatives

The source convention verified from the paper and all active code is

\[
\frac{d\hat p}{d\hat\psi}=-a,\qquad
\hat F\frac{d\hat F}{d\hat\psi}=-b.
\]

Consequently the SI GEQDSK derivative fields are

\[
PPRIME=\frac{dp}{d\psi}
=-a\frac{B_{ref}}{\mu_0R_{ref}^2},
\]

\[
FFPRIM=F\frac{dF}{d\psi}=-bB_{ref}.
\]

They reproduce the dimensional Grad-Shafranov current relation

\[
J_\phi=R\,PPRIME+\frac{FFPRIM}{\mu_0R}
=\frac{B_{ref}}{\mu_0R_{ref}}
  \left(-a\hat R-\frac{b}{\hat R}\right).
\]

This identity is tested at several radii with non-unit scales.

## Profile integration constants

The constants `a` and `b` determine derivatives only. For an explicitly supplied
reference surface \(\psi_{ref}\), pressure \(p_{ref}\), signed branch value
\(F_{ref}\), the physical profiles are

\[
p(\psi)=p_{ref}+PPRIME(\psi-\psi_{ref}),
\]

\[
F^2(\psi)=F_{ref}^2+2\,FFPRIM(\psi-\psi_{ref}).
\]

The exporter must reject negative \(F^2\). Negative pressure follows the
configured `error` or `warn_experimental` policy and is never clipped. The sign
of `FPOL` is the explicit F branch, not a square-root guess.

## Implementation ownership

All factors above are centralized in `solver/reference/units.py`. The GEQDSK
writer receives already converted physical arrays and cannot embed independent
conversion constants. Conversion metadata includes the numerical `mu0` value,
flux convention, and `2*pi` convention used for the file.

Status: **derived and unit-tested**. External GEQDSK compatibility, Q-profile
validation, and full round-trip remain Stage 2.5 acceptance items.
