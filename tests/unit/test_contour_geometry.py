from __future__ import annotations

import numpy as np
import pytest

from solver.reference.coefficient_solver import solve_coefficients_numpy, symmetric_problem
from solver.reference.contour_geometry import (
    ContourSelectionError,
    Curve,
    canonicalize_curve,
    compare_curves,
    extract_level_segments,
    midplane_intersections,
    perimeter,
    point_in_polygon,
    resample_closed_curve,
    select_physical_contour,
    signed_area,
    trace_flux_surface_by_rays,
)
from solver.reference.diagnostics import classify_critical_point
from solver.reference.flux_grid import GridSpec, evaluate_analytic_flux_grid
from solver.reference.lcfs import build_lcfs
from solver.reference.matching_surface import build_matching_surface, matching_level
from solver.reference.solovev_basis import flux


def test_non_square_flux_grid_has_frozen_axis_order() -> None:
    problem = symmetric_problem()
    solution = solve_coefficients_numpy(problem)
    grid = evaluate_analytic_flux_grid(problem, solution, GridSpec(0.85, 1.1, -0.1, 0.1, 73, 51))
    assert grid.psi_hat.shape == (51, 73)
    expected = flux(
        grid.R_hat[-2],
        grid.Z_hat[3],
        problem.a_hat,
        problem.b_hat,
        solution.coefficients_hat,
        problem.basis_indices,
    )
    assert grid.psi_hat[3, -2] == pytest.approx(float(expected), abs=0.0)


def test_selector_does_not_choose_longest_disconnected_contour() -> None:
    R = np.linspace(0.5, 2.4, 600)
    Z = np.linspace(-0.7, 0.7, 500)
    RR, ZZ = np.meshgrid(R, Z)
    small = (RR - 1.0) ** 2 + ZZ**2 - 0.2**2
    large = (RR - 1.85) ** 2 + ZZ**2 - 0.42**2
    field = small * large
    segments = extract_level_segments(R, Z, field, 0.0)

    def function(r, z):
        return ((r - 1.0) ** 2 + z**2 - 0.2**2) * (
            (r - 1.85) ** 2 + z**2 - 0.42**2
        )

    selection = select_physical_contour(
        segments,
        axis=(1.0, 0.0),
        level_hat=0.0,
        flux_function=function,
        closure_tolerance_hat=0.01,
        flux_tolerance_hat=2e-5,
        midplane_tolerance_hat=0.01,
        expected_inner_R_hat=0.8,
        expected_outer_R_hat=1.2,
    )
    chosen = selection.selected_curve.points_hat
    assert np.max(chosen[:, 0]) < 1.3
    assert abs(signed_area(chosen)) == pytest.approx(np.pi * 0.2**2, rel=2e-4)
    assert any(candidate.perimeter_hat > selection.candidates[selection.selected_index].perimeter_hat for candidate in selection.candidates)


def test_ambiguous_nested_candidates_fail_instead_of_using_length() -> None:
    theta = np.linspace(0, 2 * np.pi, 101)
    segments = tuple(
        np.column_stack([1.0 + radius * np.cos(theta), radius * np.sin(theta)])
        for radius in (0.2, 0.3)
    )

    def zero_flux(r, z):
        return np.zeros(np.broadcast(r, z).shape)

    with pytest.raises(ContourSelectionError, match="ambiguous"):
        select_physical_contour(
            segments,
            axis=(1.0, 0.0),
            level_hat=0.0,
            flux_function=zero_flux,
            closure_tolerance_hat=1e-6,
            flux_tolerance_hat=1e-12,
            midplane_tolerance_hat=0.01,
        )


def test_canonicalization_and_arclength_resampling() -> None:
    theta = np.linspace(0, 2 * np.pi, 93)
    clockwise = np.column_stack([1.0 + 0.3 * np.cos(theta), -0.2 * np.sin(theta)])
    curve = canonicalize_curve(clockwise, level_hat=2.0, method="manufactured")
    assert curve.orientation == "counter_clockwise"
    assert signed_area(curve.points_hat) > 0.0
    assert curve.points_hat[0, 0] == pytest.approx(np.max(curve.points_hat[:, 0]))
    sampled = resample_closed_curve(curve, 200)
    closed = np.vstack([sampled.points_hat, sampled.points_hat[0]])
    lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    assert np.std(lengths) / np.mean(lengths) < 0.02
    assert np.linalg.norm(sampled.points_hat[0] - sampled.points_hat[-1]) > 0.0


def test_polygon_and_midplane_helpers() -> None:
    square = np.array([[0.8, -0.2], [1.2, -0.2], [1.2, 0.2], [0.8, 0.2], [0.8, -0.2]])
    assert point_in_polygon((1.0, 0.0), square)
    assert not point_in_polygon((1.3, 0.0), square)
    assert midplane_intersections(square, 0.0) == pytest.approx((0.8, 1.2))
    assert perimeter(square) == pytest.approx(1.6)


def test_matching_level_is_gauge_invariant() -> None:
    base = matching_level(0.0, 1e-4, 1e-6)
    shifted = matching_level(7.3, 7.3001, 1e-6)
    assert shifted - 7.3 == pytest.approx(base, abs=8e-16)
    with pytest.raises(ValueError):
        matching_level(0.0, 1.0, 0.0)


def test_paper_matching_surface_contour_and_rays_agree() -> None:
    problem = symmetric_problem()
    solution = solve_coefficients_numpy(problem)
    grid = evaluate_analytic_flux_grid(problem, solution, GridSpec(0.85, 1.10, -0.10, 0.10, 401, 321))

    def function(R, Z):
        return flux(R, Z, problem.a_hat, problem.b_hat, solution.coefficients_hat, problem.basis_indices)

    psi_axis = float(function(*problem.magnetic_axis))
    psi_x = float(function(*problem.x_points[0]))
    result = build_matching_surface(
        grid,
        function,
        axis=problem.magnetic_axis,
        psi_axis_hat=psi_axis,
        psi_boundary_hat=psi_x,
        eta=1e-6,
        curve_point_count=400,
        ray_count=240,
    )
    assert result.psi_match_hat == pytest.approx((1 - 1e-6) * psi_x, abs=2e-19)
    assert result.comparison.relative_area_difference < 5e-4
    assert result.comparison.maximum_bidirectional_distance_hat < 8e-4
    assert point_in_polygon(problem.magnetic_axis, result.contour_curve.points_hat)
    assert signed_area(result.contour_curve.points_hat) > 0.0


def test_ray_trace_exact_lcfs_handles_tangent_x_rays() -> None:
    problem = symmetric_problem()
    solution = solve_coefficients_numpy(problem)

    def function(R, Z):
        return flux(R, Z, problem.a_hat, problem.b_hat, solution.coefficients_hat, problem.basis_indices)

    psi_x = float(function(*problem.x_points[0]))
    curve = trace_flux_surface_by_rays(
        function,
        axis=problem.magnetic_axis,
        level_hat=psi_x,
        domain=(0.85, 1.10, -0.10, 0.10),
        ray_count=240,
        bracket_samples=500,
        root_flux_tolerance_hat=5e-11,
    )
    values = function(curve.points_hat[:, 0], curve.points_hat[:, 1])
    assert np.max(np.abs(values - psi_x)) < 5e-11
    intersections = midplane_intersections(curve.points_hat, 0.0)
    assert intersections[0] == pytest.approx(0.95, abs=5e-4)
    assert intersections[-1] == pytest.approx(1.0489817, abs=5e-4)


@pytest.mark.parametrize(
    ("problem", "grid_spec", "expected_required_x"),
    [
        (symmetric_problem(), GridSpec(0.85, 1.10, -0.10, 0.10, 401, 321), 2),
        (symmetric_problem(x_point=(0.95, 0.08)), GridSpec(0.84, 1.10, -0.11, 0.11, 401, 341), 2),
    ],
)
def test_lcfs_reconstruction_contains_exact_saddles(problem, grid_spec, expected_required_x) -> None:
    solution = solve_coefficients_numpy(problem)
    grid = evaluate_analytic_flux_grid(problem, solution, grid_spec)
    result = build_lcfs(problem, solution, grid, curve_point_count=360, ray_count=240)
    assert len(result.required_x_points) == expected_required_x
    assert result.maximum_x_distance_hat < 1e-14
    assert result.maximum_exact_flux_error_hat < 6e-11
    assert point_in_polygon(problem.magnetic_axis, result.exact_curve.points_hat)
    assert signed_area(result.exact_curve.points_hat) > 0.0
    assert result.guide_exact_comparison.relative_area_difference < 2e-3


def test_axis_and_x_are_classified_from_hessian() -> None:
    problem = symmetric_problem()
    solution = solve_coefficients_numpy(problem)
    axis = classify_critical_point(problem, solution, *problem.magnetic_axis)
    x_point = classify_critical_point(problem, solution, *problem.x_points[0])
    assert axis.stationary and axis.classification in {"minimum", "maximum"}
    assert x_point.stationary and x_point.classification == "saddle"
    assert axis.gradient_norm < 1e-12
    assert x_point.gradient_norm < 1e-12


def test_curve_comparison_is_symmetric_and_resolves_shift() -> None:
    theta = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    a = Curve(np.column_stack([1 + 0.2 * np.cos(theta), 0.1 * np.sin(theta)]), 1.0, "a", True, "counter_clockwise")
    b = Curve(np.column_stack([1.001 + 0.2 * np.cos(theta), 0.1 * np.sin(theta)]), 1.0, "b", True, "counter_clockwise")
    comparison = compare_curves(a, b)
    assert comparison.maximum_bidirectional_distance_hat == pytest.approx(0.001, rel=0.03)
    assert comparison.relative_area_difference < 1e-10
