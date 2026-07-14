# Paper/code/Python variable map

The map deliberately distinguishes the physical reference scale (R_{ref}) from
the normalized magnetic-axis coordinate. Several originals call both “R0”. Hats
denote dimensionless quantities in the new documentation.

| Physical quantity | Paper symbol | Mathematica | MATLAB | Fortran | New Python name | Unit / normalization |
|---|---|---|---|---|---|---|
| cylindrical major-radius coordinate | (R) | `R` | `R`, grid `r` | `r`, `r0` depending routine | `R_hat`; `R_m` after conversion | (hat R=R_{SI}/R_{ref}); m in SI |
| vertical coordinate | (Z) | `Z` | `Z`, grid `z` | `z`, `z0` | `Z_hat`; `Z_m` | (hat Z=Z_{SI}/R_{ref}); m in SI |
| toroidal angle | (phi) | implicit | implicit | implicit | `phi_rad` | right-handed cylindrical radians |
| poloidal flux function | (psi) (OCR often `w`) | `psi` | `psi` | `psis`, `psi_t` | `psi_hat`; `psi_si_wb_per_rad` | (hat\psi=\psi_{SI}/(R_{ref}^2B_{ref})); GEQDSK Wb/rad |
| particular analytic solution | (psi_0) | `psi0` | `psi0` | local `psi0` in `psis` | `psi_particular_hat` | dimensionless; do not confuse with plasma Green flux |
| plasma-current Green flux | (psi_p), Eq. (6) | N/A | N/A | `psi_p` | `psi_plasma_hat` | dimensionless; SI Wb/rad after scaling |
| coil flux | (psi_c), Eq. (7) | N/A | N/A | `psi_h` | `psi_coils_hat` | dimensionless |
| total flux | (psi_p+psi_c) | analytic `psi` inside | analytic grid | `psi_p+psi_h`, hybrid output | `psi_total_hat` | exact arithmetic component sum in new solver |
| axis flux | not separately named | set to `0` in most cases | implicit zero gauge | implicit via coefficients | `psi_axis_hat` | additive gauge value |
| limiting X-point flux | (psi_X) | evaluated `psiX` | `psiX0`, perturbed `psiX` | `psiX` | `psi_boundary_hat` / `psi_x_hat` | lower limiting saddle for asymmetric case |
| Solov'ev pressure-gradient parameter | (a) | `a` | `a` | `a_con` | `a_hat` | (dhat p/dhat\psi=-a) |
| Solov'ev toroidal-field parameter | (b) | `b` | `b` | `b_con` | `b_hat` | (hat F,dhat F/dhat\psi=-b) |
| reference major radius | (R_0) in normalization text | conflated with assigned axis `R0=1` | implicit | no physical SI value | `reference_major_radius_m` | m; required for SI export |
| normalized axis R | (R_0/R_{ref}=1) in examples | `R0` | implicit | `R_axis` | `magnetic_axis.R_hat` | dimensionless |
| reference magnetic field | (B_0) | absent | absent | absent except unused physical comments | `reference_magnetic_field_t` | T; required for SI export |
| pressure | (p) | represented only through `a` | absent | `pres` in reply diagnostic | `pressure_hat`, `pressure_pa` | (hat p=p_{SI}/(B_{ref}^2/\mu_0)); absolute reference required |
| poloidal current function | (F=RB_\phi) | represented only through `b` | absent | experimental `F.dat` only | `f_hat`, `f_si_m_t` | (hat F=F_{SI}/(R_{ref}B_{ref})); sign/reference required |
| toroidal current density | (J_\phi) | implied by operator | absent | `j_phi` | `j_phi_hat`, `j_phi_a_per_m2` | (hat J=J_{SI}/[B_{ref}/(\mu_0R_{ref})]) |
| total plasma current | not used in matching equations | absent | absent | not emitted by core | `plasma_current_hat`, `plasma_current_a` | (I_{p,SI}=(B_{ref}R_{ref}/\mu_0)hat I_p) |
| homogeneous basis | (psi_i) | `psi1`...`psi7`; triangular local renumbering | same copied arrays | local values in `psis` | `basis_value(index, R_hat, Z_hat)` | paper indices 1-9 |
| expansion coefficient | (c_i) | `c1`... | hard-coded `c1`... | `c1`... parameters | `coefficients_hat` | dimensionless flux coefficients |
| magnetic axis | ((R_0,0)) in examples | `R0`, `Z=0` | implicit | `R_axis` | `magnetic_axis` | stationary point with definite Hessian |
| X point / saddle | ((R_X,Z_X)) | `Rx,Zx`; asymmetric second `Rxx,Zxx` | only in title/coefficients | stale `Rx,Zx` labels in two modules | `x_points[]`, `limiting_x_point_index` | normalized coordinate plus flux/classification |
| inner midplane boundary point | (R_i) | `Ri` | implicit | `Ri` | `inner_midplane_R_hat` | normalized R |
| outer midplane boundary point | (R_o) | `Ro` | implicit | `Ro` | `outer_midplane_R_hat` | normalized R |
| matching interpolation parameter | (eta) (paper print resembles (g)) | absent | implicit `1e-6` | `eta` | `matching_eta` | dimensionless, (0<\eta<1) |
| matching level | ((1-\eta)\psi_X) in axis-zero gauge | absent | `psimatch` | inline RHS target | `psi_match_hat` | gauge invariant formula uses axis-to-boundary difference |
| LCFS/separatrix | (psi=\psi_X) | cached contour plot | `Ana-LCFS` | `LCFSEm12` inconsistently | `lcfs` | ordered curve, explicit level/method/orientation |
| matching surface | (psi=\psi_{match}) | absent | `match-LCFS` | often `LCFSEm9` | `matching_surface` | strictly inside LCFS |
| matching points | ((R_j,Z_j)) | absent | selected/manual contour vertices | `match_points` | `matching_points` | arc-length coordinate and flux residual included |
| PF coil position | ((R_{ci},Z_{ci})) | absent | plotted only | `RZ_coil` from `coil.plt` | `coils[i].R_hat`, `.Z_hat` | normalized; SI m after scaling |
| PF coil current | (I_i) | absent | absent | `cc`, `currcoil` | `coil_currents_hat`; `.current_a` | (hat I=\mu_0 I_{SI}/(B_{ref}R_{ref})) |
| coil symmetry group | prose symmetry | absent | absent | hidden mirror sum in `Greenfunc` | `coils[i].group`, `mirror_members` | one unknown may drive two filaments |
| Green function | (G(R,Z;R',Z')) | absent | absent | `G`, `G1`, `G2` | `ring_green_hat` | dimensionless normalized flux per normalized current |
| elliptic modulus | (k) | absent | absent | local `sqrt(k11)` | `k` only in diagnostics | (0\le k<1) |
| elliptic parameter | (k^2) | absent | absent | misleading `k11`, `k21`, `k2` | `m` | SciPy `ellipk/ellipe` argument |
| Green regularization | (epsilon), Eq. (9) | absent | absent | `epsil` | `green_epsilon_hat2` | added to normalized squared distance |
| plasma integration size | numerical grid | absent | contour grid only | `nxn2` | `integration_grid.NR/NZ` | explicit non-square-capable grid |
| output grid size | numerical grid | plot-specific | contour grid | square `nxn` | `output_grid.NR/NZ` | internal arrays `(NZ,NR)` |
| response matrix | implicit Eq. (10) | absent | absent | `AA` | `coil_response_matrix` | (M\times N_{unknown}) |
| matching RHS | Eq. (10) minus (psi_p) | absent | absent | `bb` (not `B.dat`) | `matching_rhs` | dimensionless flux |
| fitted currents | (I_i) | absent | absent | `cc` | `coil_currents_hat` | dimensionless, sign explicit |
| numerical rank | N/A | absent | absent | not computed | `matrix_rank` | SVD rank with stored tolerance |
| condition number | N/A | absent | absent | not computed | `condition_number` | 2-norm from singular values |

## Coordinate and sign conventions

- The paper specifies a right-handed ((R,\phi,Z)) cylindrical system.
- The implemented Grad-Shafranov equation is
  (Delta^*\psi=-R J_\phi).
- With (mathbf B_p=(1/R)\nabla\psi\times\mathbf e_\phi),
  (B_R=-\psi_Z/R) and (B_Z=\psi_R/R). No additional (2\pi) belongs in
  these relations when (psi) is Wb/rad.
- Positive filament current means positive current in the paper/Green-function
  toroidal direction. Its mapping to an externally named clockwise direction is
  not inferred; SI output records the mathematical sign and configured toroidal
  direction.
- `psi_X` means the flux of the limiting saddle, not necessarily every stationary
  saddle in an asymmetric configuration.

## Names deliberately not preserved

The new API avoids three ambiguous legacy names:

1. `R0` is split into physical `reference_major_radius_m` and normalized
   `magnetic_axis.R_hat`;
2. `psi_p` is reserved conceptually for plasma-current Green flux, while the
   analytic particular solution is always `psi_particular_hat`;
3. `k11` becomes `m` because the stored quantity is (k^2), matching SciPy's
   argument convention.
