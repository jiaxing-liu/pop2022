# GEQDSK field mapping

All conversions are performed before constructing `GEQDSKData`; the writer is a
format-only layer. Normalized-to-SI factors are owned exclusively by
`solver/reference/units.py`.

| GEQDSK field | Project source | Conversion/validation |
|---|---|---|
| `CASE` | physical config `case_label` | printable ASCII, max 48 bytes; full identifier retained in sidecar |
| `IDUM` | writer/config | zero for project output |
| `NW`, `NH` | physical output-grid config | each >=3; deliberately permit and test `NW != NH` |
| `RDIM` | `R_max_m - R_min_m` | positive m |
| `ZDIM` | `Z_max_m - Z_min_m` | positive m |
| `RLEFT` | physical grid `R_min_m` | positive m |
| `ZMID` | `(Z_min_m + Z_max_m)/2` | m |
| `RMAXIS`, `ZMAXIS` | validated normalized magnetic axis | multiply both coordinates by `R_ref` |
| `SIMAG` | total flux at magnetic axis | `R_ref^2 B_ref * psi_axis_hat`; no `2*pi` |
| `SIBRY` | total flux at limiting LCFS | `R_ref^2 B_ref * psi_boundary_hat`; no `2*pi` |
| `RCENTR` | explicit physical config | positive m; not inferred from normalized axis |
| `BCENTR` | explicit physical config | signed T; sign must agree with `toroidal_field_sign` |
| `CURRENT` | LCFS integral of computed `J_phi` | `B_ref R_ref/mu0 * I_hat`; sign must agree with declared convention |
| `FPOL` | integrated Solov'ev F profile | explicit signed F reference and branch; m T; negative `F^2` fatal |
| `PRES` | integrated Solov'ev pressure | explicit reference surface/value; Pa; never silently clipped |
| `FFPRIM` | verified source parameter `b_hat` | constant `-b_hat B_ref` |
| `PPRIME` | verified source parameter `a_hat` | constant `-a_hat B_ref/(mu0 R_ref^2)` |
| `PSIRZ` | recomputed physical total-flux grid | `(NH,NW)` internally; R-fastest on disk; Wb/rad |
| `QPSI` | validated closed-surface q integration | signed; axis limit and boundary extrapolation explicit; never zeros/fabricated |
| `NBBBS` | validated LCFS point count | duplicate terminal point removed |
| `RBBBS`, `ZBBBS` | canonical LCFS | multiply by `R_ref`; continuous orientation and flux error checked |
| `LIMITR` | explicit limiter mode | zero, user, or marked demonstration; rectangle never inferred |
| `RLIM`, `ZLIM` | explicit physical limiter points | m; absent when `LIMITR=0` |

The two scalar-repeat records use the same `SIMAG`, `SIBRY`, `RMAXIS`, and
`ZMAXIS` values. Pressure/F arrays and QPSI are sampled on the uniform axis-to-
boundary flux grid of length `NW`, regardless of whether the numeric flux values
increase or decrease.

Implementation status: every listed field is implemented for the symmetric
baseline. Physical construction, non-square total-flux recomputation, boundary,
`LIMITR=0`, independently cross-checked CURRENT, and validated/interior-extrapolated
QPSI all pass. Third-party compatibility remains a documented release limitation.
