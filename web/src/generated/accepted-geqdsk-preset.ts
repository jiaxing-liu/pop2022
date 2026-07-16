const acceptedGeqdskPreset = {
  "format": "openfusionlab_accepted_geqdsk_preset",
  "format_version": "1.0.0",
  "physical_config_sha256": "8a9c71bcf8c7e4c20c55a0da3364671d4f068cccd48f882dabee804b7bfb8679",
  "physical_config": {
    "bcentr_t": 3.2,
    "case_label": "OFL SOLOVEV SYMMETRIC BASELINE EXPERIMENTAL",
    "f_profile": {
      "branch_sign": 1,
      "reference_f_m_t": 5.44,
      "reference_surface": "boundary"
    },
    "flux_convention": "poloidal_flux_wb_per_rad",
    "format_version": "1.0.0",
    "grid": {
      "NH": 67,
      "NW": 65,
      "R_max_m": 1.87,
      "R_min_m": 1.53,
      "Z_max_m": 0.17,
      "Z_min_m": -0.17
    },
    "limiter": {
      "mode": "none",
      "points_m": []
    },
    "plasma_current_sign": -1,
    "pressure": {
      "negative_policy": "error",
      "reference_pressure_pa": 0,
      "reference_surface": "boundary"
    },
    "q_profile": {
      "axis_first_relative_tolerance": 0.05,
      "boundary_extrapolation": "hold_last_valid",
      "boundary_fit_count": 6,
      "contour_flux_tolerance_hat": 2e-8,
      "contour_point_count": 768,
      "maximum_adjacent_relative_jump": 0.5,
      "method_relative_tolerance": 0.005,
      "minimum_gradient_hat": 1e-8,
      "ray_bracket_samples": 192,
      "ray_count": 384,
      "root_flux_tolerance_hat": 1e-11,
      "segment_quadrature_order": 4,
      "validation_fractions": [
        0.125,
        0.25,
        0.5,
        0.75,
        0.875,
        0.9375
      ]
    },
    "rcentr_m": 1.7,
    "reference_magnetic_field_t": 3.2,
    "reference_major_radius_m": 1.7,
    "toroidal_field_sign": 1,
    "two_pi_convention": "psi_equals_poloidal_flux_over_2pi",
    "validation": {
      "current_ampere_relative_failure": 0.005,
      "current_normalization_relative_failure": 2e-14,
      "f_boundary_relative_tolerance": 1e-12,
      "maximum_axis_relative_flux_error": 0.01,
      "maximum_boundary_relative_flux_error": 0.01,
      "maximum_interior_relative_flux_error": 0.01,
      "profile_derivative_relative_tolerance": 1e-8
    }
  }
} as const;
export default acceptedGeqdskPreset;
