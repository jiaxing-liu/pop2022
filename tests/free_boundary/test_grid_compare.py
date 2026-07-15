from __future__ import annotations

import numpy as np

from solver.free_boundary.grid_compare import bicubic_common_core_field_difference


def test_bicubic_common_core_preserves_non_square_asymmetric_cubic_field() -> None:
    """The convergence transfer is Z,R ordered and exact for cubic fields."""

    reference_R = np.linspace(0.82, 1.18, 129)
    reference_Z = np.linspace(-0.18, 0.18, 131)
    candidate_R = np.linspace(0.82, 1.18, 193)
    candidate_Z = np.linspace(-0.18, 0.18, 196)

    def flux(R, Z):
        return (
            0.37
            + 0.18 * R
            - 0.41 * Z
            + 0.13 * R**2
            - 0.17 * R * Z
            + 0.23 * Z**2
            + 0.11 * R**3
            - 0.19 * R**2 * Z
            + 0.29 * R * Z**2
            - 0.31 * Z**3
        )

    reference = flux(*np.meshgrid(reference_R, reference_Z, indexing="xy"))
    candidate = flux(*np.meshgrid(candidate_R, candidate_Z, indexing="xy"))
    result = bicubic_common_core_field_difference(
        reference_R,
        reference_Z,
        reference,
        candidate_R,
        candidate_Z,
        candidate,
        reference_axis_psi_hat=0.0,
        reference_flux_span_hat=1.0,
    )
    assert result["field_interpolation"] == "bicubic_spline_ZR"
    assert result["common_core_point_count"] > 100
    assert result["field_over_reference_span"] < 1.0e-12
    assert result["field_rms_over_reference_span"] < 1.0e-13


def test_bicubic_common_core_never_extrapolates_outside_candidate_box() -> None:
    reference_R = np.linspace(0.80, 1.20, 101)
    reference_Z = np.linspace(-0.20, 0.20, 103)
    candidate_R = np.linspace(0.82, 1.18, 91)
    candidate_Z = np.linspace(-0.18, 0.18, 93)
    reference = np.add.outer(reference_Z, 2.0 * reference_R)
    candidate = np.add.outer(candidate_Z, 2.0 * candidate_R)
    result = bicubic_common_core_field_difference(
        reference_R,
        reference_Z,
        reference,
        candidate_R,
        candidate_Z,
        candidate,
        reference_axis_psi_hat=0.0,
        reference_flux_span_hat=10.0,
    )
    assert result["common_core_point_count"] < reference.size
    assert result["field_over_reference_span"] < 1.0e-13
