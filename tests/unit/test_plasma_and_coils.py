from __future__ import annotations

import numpy as np
import pytest

from solver.reference.coefficient_solver import solve_coefficients_numpy, symmetric_problem
from solver.reference.coil_response import (
    coil_flux_at_points,
    independent_configuration,
    mirrored_pair_configuration,
    unit_response_matrix,
)
from solver.reference.contour_geometry import Curve
from solver.reference.flux_grid import GridSpec
from solver.reference.pf_current_solver import matching_rhs, solve_pf_currents
from solver.reference.plasma_current import (
    build_nested_midpoint_source,
    build_tensor_trapezoid_source,
    plasma_flux_at_points,
    points_in_polygon,
    trapezoid_weights,
)


def circle_curve(radius: float = 0.2, count: int = 720) -> Curve:
    theta = np.linspace(0.0, 2.0 * np.pi, count, endpoint=False)
    return Curve(
        np.column_stack([1.0 + radius * np.cos(theta), radius * np.sin(theta)]),
        1.0,
        "circle",
        True,
        "counter_clockwise",
    )


def test_polygon_mask_and_trapezoid_weights_on_manufactured_geometry() -> None:
    curve = circle_curve()
    R = np.array([[1.0, 1.3], [0.9, 0.7]])
    Z = np.array([[0.0, 0.0], [0.19, 0.0]])
    expected = np.array([[True, False], [False, False]])
    np.testing.assert_array_equal(points_in_polygon(R, Z, curve.points_hat), expected)
    coordinates = np.array([0.0, 0.2, 0.5, 1.0])
    weights = trapezoid_weights(coordinates)
    assert np.sum(weights) == pytest.approx(1.0)
    np.testing.assert_allclose(weights, [0.1, 0.25, 0.4, 0.25])


def test_tensor_and_nested_current_integrals_converge_for_circle() -> None:
    problem = symmetric_problem(a_hat=0.0, b_hat=-1.0)
    curve = circle_curve(radius=0.2)
    tensor = build_tensor_trapezoid_source(problem, curve, GridSpec(0.79, 1.21, -0.21, 0.21, 301, 299))
    nested = build_nested_midpoint_source(problem, curve, radial_count=240, vertical_count=240)
    # J=1/R is not constant, so compare the two independent quadratures rather
    # than using pi*r^2 as a current truth. Their geometric areas do have a truth.
    assert tensor.plasma_area_hat2 == pytest.approx(np.pi * 0.2**2, rel=4e-3)
    assert nested.plasma_area_hat2 == pytest.approx(np.pi * 0.2**2, rel=2e-4)
    assert tensor.plasma_current_hat == pytest.approx(nested.plasma_current_hat, rel=4e-3)


def test_plasma_flux_is_linear_in_weighted_source() -> None:
    problem = symmetric_problem()
    curve = circle_curve()
    source = build_nested_midpoint_source(problem, curve, radial_count=50, vertical_count=50)
    field_R = np.array([0.8, 1.0, 1.3])
    field_Z = np.array([0.0, 0.1, -0.2])
    result = plasma_flux_at_points(source, field_R, field_Z, chunk_size=2)
    doubled = source.__class__(
        **{
            **source.__dict__,
            "weighted_current_hat": 2.0 * source.weighted_current_hat,
            "plasma_current_hat": 2.0 * source.plasma_current_hat,
        }
    )
    np.testing.assert_allclose(plasma_flux_at_points(doubled, field_R, field_Z), 2.0 * result)


def test_mirrored_and_independent_coil_group_responses() -> None:
    upper = np.array([[0.7, 0.4], [1.3, 0.2]])
    filaments, groups = mirrored_pair_configuration(upper)
    fields_R = np.array([0.95, 1.05])
    fields_Z = np.array([-0.03, 0.04])
    matrix = unit_response_matrix(fields_R, fields_Z, filaments, groups)
    assert matrix.shape == (2, 2)
    independent_filaments, independent_groups = independent_configuration(
        np.array([[0.7, 0.4], [0.7, -0.4], [1.3, 0.2], [1.3, -0.2]])
    )
    independent = unit_response_matrix(
        fields_R, fields_Z, independent_filaments, independent_groups
    )
    np.testing.assert_allclose(matrix[:, 0], independent[:, 0] + independent[:, 1])
    np.testing.assert_allclose(matrix[:, 1], independent[:, 2] + independent[:, 3])


def test_coil_flux_is_response_matrix_times_current() -> None:
    filaments, groups = mirrored_pair_configuration(np.array([[0.7, 0.4], [1.3, 0.2]]))
    R = np.array([[0.9, 1.0], [1.1, 1.2]])
    Z = np.array([[-0.1, -0.1], [0.1, 0.1]])
    currents = np.array([2.0, -3.0])
    matrix = unit_response_matrix(R, Z, filaments, groups)
    expected = (matrix @ currents).reshape(R.shape)
    np.testing.assert_allclose(coil_flux_at_points(R, Z, filaments, groups, currents), expected)


def test_pf_solver_reports_rank_condition_and_residual() -> None:
    matrix = np.array([[1.0, 0.5], [0.2, 2.0], [1.5, -0.4]])
    expected_current = np.array([2.0, -1.0])
    rhs = matrix @ expected_current
    solution = solve_pf_currents(matrix, rhs, flux_span_hat=1.0)
    assert solution.success
    assert solution.method == "numpy_svd_lstsq"
    assert solution.matrix_rank == 2
    np.testing.assert_allclose(solution.currents_hat, expected_current, atol=2e-15)
    assert solution.maximum_matching_error < 2e-15

    square = matrix[:2]
    direct = solve_pf_currents(
        square,
        square @ expected_current,
        flux_span_hat=1.0,
    )
    assert direct.success
    assert direct.method == "numpy_solve_with_svd_diagnostics"
    np.testing.assert_allclose(direct.currents_hat, expected_current, atol=2e-15)


def test_pf_solver_rejects_bad_systems() -> None:
    with pytest.raises(ValueError, match="underdetermined"):
        solve_pf_currents(np.ones((1, 2)), np.ones(1), flux_span_hat=1.0)
    rank_deficient = solve_pf_currents(
        np.array([[1.0, 1.0], [2.0, 2.0]]),
        np.array([1.0, 2.0]),
        flux_span_hat=1.0,
    )
    assert not rank_deficient.success
    assert rank_deficient.matrix_rank == 1


def test_matching_rhs_does_not_confuse_legacy_B_file_meaning() -> None:
    plasma = np.array([-7.2e-4, -6.1e-4])
    target = 1.0e-4
    np.testing.assert_allclose(matching_rhs(target, plasma), [8.2e-4, 7.1e-4])
