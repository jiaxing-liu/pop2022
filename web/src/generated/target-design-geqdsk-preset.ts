const targetDesignGeqdskPreset = {
  "format": "openfusionlab_target_design_geqdsk_preset",
  "format_version": "1.0.0",
  "physical_config_sha256": "7c16cad28d4fc31bb455ccb3431f760d35c68be772aed2f55cd98aa03062c890",
  "physical_config": {
    "format_version": "1.0.0",
    "case_label": "OFL TARGET DESIGN EXPERIMENTAL",
    "reference_major_radius_m": 1.7,
    "reference_magnetic_field_t": 3.2,
    "rcentr_m": 1.7,
    "bcentr_t": 3.2,
    "toroidal_field_sign": 1,
    "plasma_current_sign": -1,
    "flux_convention": "poloidal_flux_wb_per_rad",
    "two_pi_convention": "psi_equals_poloidal_flux_over_2pi",
    "pressure": {
      "reference_surface": "boundary",
      "reference_pressure_pa": 0,
      "negative_policy": "error"
    },
    "f_profile": {
      "reference_surface": "boundary",
      "reference_f_m_t": 5.44,
      "branch_sign": 1
    },
    "grid": {
      "R_min_m": 1.53,
      "R_max_m": 1.87,
      "Z_min_m": -0.17,
      "Z_max_m": 0.17,
      "NW": 65,
      "NH": 67
    },
    "limiter": {
      "mode": "none",
      "points_m": []
    },
    "q_profile": {
      "ray_count": 384,
      "ray_bracket_samples": 192,
      "contour_point_count": 768,
      "segment_quadrature_order": 4,
      "validation_fractions": [
        0.125,
        0.25,
        0.5,
        0.75,
        0.875,
        0.9375
      ],
      "root_flux_tolerance_hat": 1e-11,
      "contour_flux_tolerance_hat": 2e-8,
      "minimum_gradient_hat": 1e-8,
      "method_relative_tolerance": 0.005,
      "axis_first_relative_tolerance": 0.05,
      "maximum_adjacent_relative_jump": 0.5,
      "boundary_extrapolation": "hold_last_valid",
      "boundary_fit_count": 6
    },
    "validation": {
      "maximum_boundary_relative_flux_error": 0.01,
      "maximum_axis_relative_flux_error": 0.01,
      "maximum_interior_relative_flux_error": 0.01,
      "current_normalization_relative_failure": 2e-14,
      "current_ampere_relative_failure": 0.005,
      "f_boundary_relative_tolerance": 1e-12,
      "profile_derivative_relative_tolerance": 1e-8
    }
  }
} as const;
export default targetDesignGeqdskPreset;
