# Input and output schema

## Versioning

All JSON documents contain:

```json
{
  "format_version": "1.0.0",
  "model": "solovev_fixed_boundary_green_pf",
  "solver_version": "<package version + git commit>"
}
```

Unknown major versions are rejected. Unknown minor fields may be retained with a
warning. Every coordinate, flux, current, field, and pressure field includes a
unit or a `_hat`/SI suffix; unitless unlabeled values are not accepted at API
boundaries.

## Stage 2 normalized case input

The canonical case file is JSON. A concise structural example is:

```json
{
  "format_version": "1.0.0",
  "model": "solovev_fixed_boundary_green_pf",
  "case_id": "symmetric_baseline",
  "source": {"a_hat": 1.2, "b_hat": -1.0},
  "shape": {
    "family": "up_down_symmetric_4term",
    "basis_indices": [1, 2, 3, 4],
    "magnetic_axis": {"R_hat": 1.0, "Z_hat": 0.0},
    "x_points": [{"R_hat": 0.95, "Z_hat": 0.06}],
    "limiting_x_point_index": 0,
    "inner_midplane_R_hat": null,
    "outer_midplane_R_hat": null,
    "flux_gauge": "axis_zero"
  },
  "coils": {
    "filaments": [
      {"id": "PF1U", "R_hat": 0.668729, "Z_hat": 0.4780712},
      {"id": "PF1L", "R_hat": 0.668729, "Z_hat": -0.4780712}
    ],
    "current_groups": [
      {"id": "PF1_pair", "members": [
        {"filament_id": "PF1U", "multiplier": 1.0},
        {"filament_id": "PF1L", "multiplier": 1.0}
      ]}
    ]
  },
  "geometry": {
    "contour_grid": {"R_min_hat": 0.85, "R_max_hat": 1.10,
                     "Z_min_hat": -0.10, "Z_max_hat": 0.10,
                     "NR": 251, "NZ": 201},
    "matching_eta": 1e-6,
    "matching_point_count": 7,
    "matching_point_mode": "legacy_reference",
    "canonical_curve_points": 512,
    "ray_count": 360
  },
  "integration": {
    "grid": {"R_min_hat": 0.94, "R_max_hat": 1.06,
             "Z_min_hat": -0.07, "Z_max_hat": 0.07,
             "NR": 100, "NZ": 100},
    "mask_policy": "node_center_polygon",
    "quadrature": "tensor_trapezoid",
    "green_epsilon_hat2": 1e-12,
    "chunk_size": 128
  },
  "output_grid": {
    "R_min_hat": 0.9, "R_max_hat": 1.1,
    "Z_min_hat": -0.1, "Z_max_hat": 0.1,
    "NR": 100, "NZ": 100
  },
  "solver": {
    "coefficient_method": "independent_numpy_and_sympy",
    "pf_method": "svd_lstsq",
    "rank_rcond": null,
    "condition_warning": 1e9,
    "condition_failure": 1e13
  },
  "validation": {
    "reference_artifacts": [],
    "tolerances": {}
  }
}
```

The full checked-in baseline files contain all coil members/groups; the shortened
example above is illustrative only and is not runnable as a seven-unknown case.

### Required normalized fields

| Field | Type/range | Meaning |
|---|---|---|
| `case_id` | nonempty string | stable output/regression identifier |
| `source.a_hat`, `source.b_hat` | finite float | verified Solov'ev derivative parameters |
| `shape.family` | supported enum | symmetric 4-term, asymmetric 7-term, or triangularity 6-term |
| `shape.basis_indices` | unique integer list | paper basis ordering; must match family/constraint count |
| `shape.magnetic_axis` | finite R>0, Z | target axis |
| `shape.x_points` | nonempty coordinate list | target stationary saddles; symmetric mirroring may be declared rather than duplicated |
| `shape.limiting_x_point_index` | valid index | saddle whose flux defines LCFS |
| `shape.inner_midplane_R_hat`, `outer...` | finite R>0 or null | mandatory for triangularity constraints; optional validation targets otherwise |
| `shape.flux_gauge` | enum | `axis_zero` or explicitly described boundary-zero gauge |
| `coils.filaments` | unique IDs, finite R>0/Z | every physical filament |
| `coils.current_groups` | unique IDs and existing members | one solved unknown per group; multipliers explicit |
| `geometry.matching_eta` | (0<\eta<1) | never auto-adjusted |
| `geometry.matching_point_count` | positive integer | fit rows before any declared symmetry expansion |
| `geometry.matching_point_mode` | enum | `arclength_full`, `arclength_independent_half`, or `legacy_reference` |
| `geometry.contour_grid` | positive extents/counts, R min >0 | marching-contour grid |
| `geometry.canonical_curve_points`, `ray_count` | >=16 | canonical output and independent ray validation counts |
| `integration.grid` | valid nonempty grid, R min >0 | source quadrature domain; must cover LCFS |
| `integration.mask_policy` | supported enum | boundary-cell policy recorded in result |
| `integration.quadrature` | supported enum | primary tensor trapezoid or explicit regression method |
| `integration.green_epsilon_hat2` | finite >=0 | squared normalized-distance regularizer |
| `output_grid` | valid R/Z bounds and `NR,NZ>=3` | one grid for all output components; non-square allowed |
| `solver` | methods and finite thresholds | rank/condition/failure policy |
| `validation.tolerances` | named finite nonnegative values | explicit deviations from project defaults |

If coil positions, limiting saddle, triangularity midplane inputs, or a required
surface cannot be reconstructed, the normalized solve is blocked. Copied stale
Fortran labels are not accepted as substitutes.

## Legacy reference option

For exact source reproduction only, `matching_point_mode="legacy_reference"`
may point to an immutable two-column file and its SHA-256. The result records that
the points are not arc-length samples. Production/default geometry still builds
and validates an independent arc-length/ray surface.

## Stage 2.5 physical/GEQDSK configuration

GEQDSK export uses a separate explicit JSON configuration. Required fields are:

| Field | Unit/type | Rule |
|---|---|---|
| `reference_major_radius_m` | m, finite >0 | converts normalized R/Z and current scale |
| `reference_magnetic_field_t` | T magnitude, finite >0 | normalization magnitude |
| `rcentr_m` | m, finite >0 | GEQDSK reference radius |
| `bcentr_t` | T, finite nonzero | signed toroidal field at `rcentr_m` |
| `toroidal_field_sign` | `-1` or `+1` | must agree with `bcentr_t` and configured F branch |
| `plasma_current_sign` | `-1` or `+1` | convention mapping; computed CURRENT must agree unless explicit override mode is declared |
| `flux_convention` | fixed enum | `poloidal_flux_wb_per_rad`; any other convention is rejected in this milestone |
| `two_pi_convention` | fixed enum | `psi_equals_poloidal_flux_over_2pi` |
| `pressure.reference_surface` | `axis`, `boundary`, or explicit normalized psi | mandatory integration constant |
| `pressure.reference_pressure_pa` | Pa, finite | mandatory; negative-pressure policy also explicit |
| `pressure.negative_policy` | `error` or `warn_experimental` | no clipping |
| `f_profile.reference_surface` | as above | mandatory |
| `f_profile.reference_f_m_t` | m T, finite nonzero | mandatory magnitude/sign/branch anchor |
| `f_profile.branch_sign` | `-1` or `+1` | must agree with reference F |
| `grid.R_min_m`, `R_max_m`, `Z_min_m`, `Z_max_m` | m | GEQDSK rectangle; must contain axis/LCFS |
| `grid.NW`, `grid.NH` | integers >=3 | explicitly tested with `NW != NH` |
| `limiter.mode` | `none`, `user`, or `demonstration` | rectangle is never silently used as a limiter |
| `limiter.points_m` | coordinate list | mandatory for user/demonstration modes; demo labeling retained in metadata |
| `q_profile` | method, levels, tolerances, extrapolation | boundary singularity and validation policy explicit |
| `case_label` | up to 48 display characters | deterministically formatted into GEQDSK header |

There are no hidden physical defaults. Checked-in demonstration configurations
may choose explicit values, but every such choice is serialized into result
metadata and marked as a demonstration rather than inferred from the paper.

An explicit expert-only `current_override` mode may be supported later, but the
default GEQDSK `CURRENT` is always integrated from (J_\phi). Any override is
prominently marked and cannot claim ordinary validation.

## Stage 2 command

```text
python -m solver.reference.cli \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline/
```

The command returns nonzero if overall success is false. Partial diagnostic files
may still be written with an explicit failure status.

## Stage 2 output directory

At minimum:

```text
output/symmetric_baseline/
├── result.json
├── input.json
├── diagnostics.json
├── coefficients.csv
├── coil_currents.csv
├── magnetic_axis.csv
├── x_points.csv
├── lcfs_raw.csv
├── lcfs.csv
├── matching_surface_raw.csv
├── matching_surface.csv
├── matching_points.csv
├── flux_grid.npz
├── flux_grid.csv
├── equilibrium.png
└── convergence_summary.json
```

### `result.json`

Required top-level content:

- `format_version`, `solver_version`, Git commit, UTC generation time;
- `model`, `case_id`, exact normalized input, and normalization state;
- basis ordering, coefficients, coefficient matrix/RHS diagnostics;
- `psi_axis_hat`, `psi_boundary_hat`, `psi_match_hat`, eta;
- magnetic-axis and every X-point coordinate/gradient/Hessian/classification;
- LCFS/matching geometry, area, perimeter, crossings, closure/orientation, and
  direct flux error;
- coil filament/group definitions and normalized currents;
- plasma/coil/total flux summary statistics;
- plasma current, Green epsilon, grids, array axis order;
- all fit and dense-validation residuals, ranks, singular values, conditions;
- elapsed times by stage;
- `success`, `status`, stage statuses, warnings, and fatal errors.

The unified diagnostic names include at least:

```text
residual_norm
relative_residual
matrix_rank
condition_number
maximum_matching_error
rms_matching_error
lcfs_flux_error
grid_size
eta
green_epsilon_hat2
number_of_matching_points
number_of_coil_unknowns
elapsed_time_s
warnings
success
status
```

### CSV schemas

- `coefficients.csv`: `basis_index,coefficient_hat,sympy_value_hat,
  absolute_difference`.
- `coil_currents.csv`: `group_id,filament_ids,R_hat_summary,Z_hat_summary,
  current_hat,current_a_if_scaled,symmetry_relation`. The SI column is populated
  only when the forward bundle has an explicit resolved physical scale; it is
  blank for a purely normalized run.
- `magnetic_axis.csv`: one row with coordinate, flux, gradient, Hessian values and
  classification.
- `x_points.csv`: one row per target/candidate with limiting flag and the same
  critical-point diagnostics.
- `lcfs*.csv`, `matching_surface*.csv`: `index,R_hat,Z_hat,arc_length_hat,
  normalized_arc,psi_hat,flux_error_hat`.
- `matching_points.csv`: surface columns plus fitting-row/symmetry metadata.
- `flux_grid.csv`: long format in GEQDSK-compatible order with
  `z_index,r_index,Z_hat,R_hat,psi_plasma_hat,psi_coils_hat,psi_total_hat,
  psi_analytic_hat,inside_lcfs`.

### `flux_grid.npz`

Required keys:

```text
R_hat                 shape (NR,)
Z_hat                 shape (NZ,)
psi_plasma_hat        shape (NZ,NR)
psi_coils_hat         shape (NZ,NR)
psi_total_hat         shape (NZ,NR)
psi_analytic_hat      shape (NZ,NR)
inside_lcfs           shape (NZ,NR), bool
```

Metadata stored alongside the NPZ records that axis 0 is Z and axis 1 is R.

### Preview PNG

The PNG shows analytic/total flux, LCFS, matching surface/points, axis, X points,
and coils. It is a human preview only and never an acceptance oracle.

## GEQDSK commands and outputs

```text
python -m solver.geqdsk.cli export \
  --result output/symmetric_baseline/result.json \
  --config reference/inputs/geqdsk_physical_scale.json \
  --output output/symmetric_baseline/gfile

python -m solver.geqdsk.cli validate output/symmetric_baseline/gfile
python -m solver.geqdsk.cli inspect output/symmetric_baseline/gfile
```

Export also writes a sidecar diagnostic JSON containing:

- unit-conversion summary and all scale inputs;
- flux and (2\pi) conventions;
- integrated plasma current and sign checks;
- LCFS conversion/error/orientation checks;
- pressure/F derivative and reconstruction consistency;
- Q method/convergence/validation status;
- writer format and independent-parser results;
- external compatibility status;
- `production_ready` distinct from file-write success.

The g-file itself follows the supplied fixed-field order and contains no invented
metadata extension that would break standard readers. Experimental status is
therefore carried in the sidecar, CLI output, deterministic case label where safe,
and project documentation.

## M3 PF-response input/output draft

The reviewed numerical fixture is
`reference/inputs/pf_response_model_v1.json`. It is deliberately marked
`specification_fixture_not_yet_executable`; M7 will freeze the public browser
schema only after M6 qualifies the solver.

Every response request/result must declare exactly one model:

| Model | Required constraints | Required truth/export fields |
|---|---|---|
| `frozen_source_preview` | qualified baseline ID, absolute/delta PF group currents, preview tolerances | `is_equilibrium=false`, `geqdsk_export_allowed=false`, frozen-source ID, validity radius |
| `solovev_free_boundary_fixed_ip_paxis` | forward anchor, independently converged continuum `I_p_hat`, accepted exact-anchor ID, `p_axis_hat`, boundary pressure/F reference, PF currents, machine-readable supported domain, domain, continuation/topology/solver config | `is_equilibrium=true` only after convergence; export remains false until the separate M6 exact-GEQDSK gate |

Required exact-result diagnostics include model/schema/solver versions, input and
last-accepted IDs, current-path progress, `a,b`, flux span, current moments,
`I_p`/`p_axis` residuals, nonlinear/PDE/Green-boundary residuals, source-support
error, axis and all stationary candidates, LCFS/topology state, domain margin,
pressure/`F^2` validity, grid order, elapsed iterations/steps, warnings, failure
state, `success`, and export permission.

Before M6, `public_exact_domain_before_m6="empty"`; M5 nonzero paths are
`experimental_unqualified`. After M6 every request must satisfy the accepted
`supported_current_domain.json` per-group, coupled, forcing, and topology bounds.
No default current range or clipping is permitted. Results retain both
`forward_matched_anchor` and `free_boundary_anchor` identities and bridge errors.

A failed result contains no equilibrium arrays/LCFS payload and references the
last accepted result without copying it. Inputs outside configured current bounds
fail; they are never clipped. Stable terminal states are listed in
`PF_CURRENT_RESPONSE_MODEL.md`.

## Data integrity

- Input JSON is copied byte-for-byte or canonicalized with its SHA-256 recorded.
- Original POP artifacts are never overwritten.
- Output directories include solver/Git versions and generation time.
- CSV/NPZ/JSON coordinates and fields are cross-checked against one another.
- A failed run cannot leave a prior `success=true` result under the same output
path; write completion uses temporary files and atomic replacement within the
requested project output directory.

### Executable M5 bundle

`reference/inputs/free_boundary_anchor.json` is the canonical executable request.
Its `profile` object is mandatory and contains finite
`axis_pressure_target_hat`, `boundary_pressure_hat`, and nonzero
`boundary_f_hat`; omission is a schema failure rather than an invitation to use
hidden defaults. The canonical request hash and all three values are copied into
result provenance/state content addressing.
`python -m solver.free_boundary.cli --request ... --output ...` atomically writes
`result.json`, raw and presentation-gauge fields in `equilibrium_grid.npz`,
LCFS/critical/current/iteration CSVs, a PNG, and invariant/bridge evidence. Raw
arrays preserve `psi_plasma+psi_coils=psi_total`; the axis-zero presentation
field is a separately named array.

Successful M5 JSON declares `is_equilibrium=true` together with
`qualification_status=experimental_unqualified`,
`exact_geqdsk_qualified=false`, and `geqdsk_export_allowed=false`. A failed
bundle has diagnostics/request/marker only, never stale field or LCFS data.
