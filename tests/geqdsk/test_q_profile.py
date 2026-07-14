from __future__ import annotations

from functools import lru_cache

import numpy as np
import pytest

from solver.geqdsk.profiles import FProfileConfig, PressureProfileConfig, build_solovev_profiles
from solver.geqdsk.q_profile import (
    QProfileSettings,
    axis_q_from_hessian,
    build_q_profile,
    integrate_q_on_curve,
)
from solver.reference.coefficient_solver import solve_coefficients_numpy
from solver.reference.contour_geometry import Curve
from solver.reference.diagnostics import classify_critical_point
from solver.reference.flux_grid import GridSpec, evaluate_analytic_flux_grid
from solver.reference.io import load_case
from solver.reference.solovev_basis import derivative, flux
from solver.reference.units import PhysicalScale


def circular_surface(*, center_R: float, radius: float, point_count: int) -> Curve:
    theta = np.linspace(0.0, 2.0 * np.pi, point_count, endpoint=False)
    return Curve(
        np.column_stack(
            (center_R + radius * np.cos(theta), radius * np.sin(theta))
        ),
        level_hat=0.0,
        method="manufactured_circular_surface",
        is_closed=True,
        orientation="counter_clockwise",
    )


def test_manufactured_circular_q_has_exact_sign_scale_and_no_extra_two_pi() -> None:
    center_R = 1.3
    radius = 0.16
    curvature = 2.4
    f_hat = -3.2
    curve = circular_surface(center_R=center_R, radius=radius, point_count=2048)

    def dR(R, Z):
        return curvature * (R - center_R)

    def dZ(R, Z):
        return curvature * Z

    q_arclength, q_fieldline, minimum_gradient = integrate_q_on_curve(
        curve,
        f_hat=f_hat,
        dpsi_dR_hat=dR,
        dpsi_dZ_hat=dZ,
        flux_orientation=1,
        segment_quadrature_order=6,
        minimum_gradient_hat=1e-12,
    )
    expected = f_hat / (curvature * np.sqrt(center_R**2 - radius**2))
    assert q_arclength == pytest.approx(expected, rel=2e-6)
    assert q_fieldline == pytest.approx(expected, rel=2e-6)
    assert q_arclength != pytest.approx(expected / (2.0 * np.pi), rel=1e-3)
    assert minimum_gradient == pytest.approx(curvature * radius, rel=2e-6)


def test_axis_hessian_limit_matches_circular_surface_limit_and_flux_orientation() -> None:
    center_R = 1.3
    curvature = 2.4
    f_hat = -3.2
    q_axis = axis_q_from_hessian(
        axis_R_hat=center_R,
        f_axis_hat=f_hat,
        psi_RR_hat=curvature,
        psi_RZ_hat=0.0,
        psi_ZZ_hat=curvature,
        flux_orientation=1,
    )
    assert q_axis == pytest.approx(f_hat / (center_R * curvature))

    q_maximum = axis_q_from_hessian(
        axis_R_hat=center_R,
        f_axis_hat=f_hat,
        psi_RR_hat=-curvature,
        psi_RZ_hat=0.0,
        psi_ZZ_hat=-curvature,
        flux_orientation=-1,
    )
    assert q_maximum == pytest.approx(-f_hat / (center_R * curvature))


def test_q_rejects_wrong_axis_type_clockwise_curve_or_x_point_gradient() -> None:
    with pytest.raises(ValueError, match="definite"):
        axis_q_from_hessian(
            axis_R_hat=1.0,
            f_axis_hat=1.0,
            psi_RR_hat=1.0,
            psi_RZ_hat=0.0,
            psi_ZZ_hat=-1.0,
            flux_orientation=1,
        )
    with pytest.raises(ValueError, match="orientation"):
        axis_q_from_hessian(
            axis_R_hat=1.0,
            f_axis_hat=1.0,
            psi_RR_hat=-1.0,
            psi_RZ_hat=0.0,
            psi_ZZ_hat=-1.0,
            flux_orientation=1,
        )

    curve = circular_surface(center_R=1.0, radius=0.1, point_count=64)
    clockwise = Curve(
        curve.points_hat[::-1], 0.0, "clockwise", True, "clockwise"
    )
    with pytest.raises(ValueError, match="counter-clockwise"):
        integrate_q_on_curve(
            clockwise,
            f_hat=1.0,
            dpsi_dR_hat=lambda R, Z: R - 1.0,
            dpsi_dZ_hat=lambda R, Z: Z,
            flux_orientation=1,
            segment_quadrature_order=4,
            minimum_gradient_hat=1e-12,
        )
    with pytest.raises(ValueError, match="below configured minimum"):
        integrate_q_on_curve(
            curve,
            f_hat=1.0,
            dpsi_dR_hat=lambda R, Z: np.zeros_like(R),
            dpsi_dZ_hat=lambda R, Z: np.zeros_like(R),
            flux_orientation=1,
            segment_quadrature_order=4,
            minimum_gradient_hat=1e-12,
        )


@lru_cache(maxsize=None)
def _symmetric_q_result(
    *,
    ray_count: int = 128,
    contour_point_count: int = 256,
    grid_NR: int = 301,
    grid_NZ: int = 303,
    contour_flux_tolerance_hat: float = 2e-8,
):
    case = load_case("reference/inputs/symmetric_baseline.json")
    solution = solve_coefficients_numpy(case.problem)
    source_grid = case.geometry.contour_grid
    grid = evaluate_analytic_flux_grid(
        case.problem,
        solution,
        GridSpec(
            source_grid.R_min_hat,
            source_grid.R_max_hat,
            source_grid.Z_min_hat,
            source_grid.Z_max_hat,
            grid_NR,
            grid_NZ,
        ),
    )
    axis = classify_critical_point(
        case.problem, solution, *case.problem.magnetic_axis
    )

    def evaluate(operator, R, Z):
        return derivative(
            operator,
            R,
            Z,
            case.problem.a_hat,
            case.problem.b_hat,
            solution.coefficients_hat,
            case.problem.basis_indices,
        )

    def flux_function(R, Z):
        return flux(
            R,
            Z,
            case.problem.a_hat,
            case.problem.b_hat,
            solution.coefficients_hat,
            case.problem.basis_indices,
        )

    limiting_x = case.problem.x_points[case.problem.limiting_x_point_index]
    psi_boundary = float(flux_function(*limiting_x))
    scale = PhysicalScale(1.7, 3.2)
    physical_profiles = build_solovev_profiles(
        simag_wb_per_rad=float(scale.flux_to_si(axis.psi_hat)),
        sibry_wb_per_rad=float(scale.flux_to_si(psi_boundary)),
        nw=17,
        a_hat=case.problem.a_hat,
        b_hat=case.problem.b_hat,
        scale=scale,
        pressure=PressureProfileConfig("boundary", 0.0, "error"),
        f_profile=FProfileConfig("boundary", 5.44, 1),
    )
    result = build_q_profile(
        grid=grid,
        flux_function=flux_function,
        dpsi_dR_hat=lambda R, Z: evaluate("dR", R, Z),
        dpsi_dZ_hat=lambda R, Z: evaluate("dZ", R, Z),
        axis=case.problem.magnetic_axis,
        psi_axis_hat=axis.psi_hat,
        psi_boundary_hat=psi_boundary,
        axis_hessian_hat=axis.hessian_hat,
        fpol_m_t=physical_profiles.fpol_m_t,
        scale=scale,
        settings=QProfileSettings(
            ray_count=ray_count,
            ray_bracket_samples=128,
            contour_point_count=contour_point_count,
            segment_quadrature_order=4,
            validation_fractions=(0.25, 0.5, 0.75, 0.875),
            root_flux_tolerance_hat=1e-11,
            contour_flux_tolerance_hat=contour_flux_tolerance_hat,
            minimum_gradient_hat=1e-8,
            method_relative_tolerance=5e-3,
            axis_first_relative_tolerance=0.15,
            maximum_adjacent_relative_jump=0.5,
            boundary_extrapolation="hold_last_valid",
            boundary_fit_count=4,
        ),
    )
    return result


def test_symmetric_paper_case_q_passes_ray_contour_and_fieldline_validation() -> None:
    result = _symmetric_q_result()
    assert result.success, result.errors
    assert result.q_axis > 0.0
    assert np.all(result.qpsi > 0.0)
    assert result.q_boundary == result.qpsi[-2]
    assert result.maximum_formula_relative_difference < 5e-3
    assert result.maximum_ray_contour_relative_difference < 5e-3
    assert len([item for item in result.surfaces if item.q_contour_arclength is not None]) == 4


def test_q_ray_and_contour_resampling_converge() -> None:
    coarse = _symmetric_q_result(ray_count=96, contour_point_count=192)
    medium = _symmetric_q_result(ray_count=192, contour_point_count=384)
    fine = _symmetric_q_result(ray_count=384, contour_point_count=768)
    assert coarse.success and medium.success and fine.success

    def relative(first, second):
        return np.max(
            np.abs(first.qpsi - second.qpsi)
            / np.maximum(np.abs(second.qpsi), np.finfo(float).tiny)
        )

    coarse_change = relative(coarse, medium)
    fine_change = relative(medium, fine)
    assert fine_change < coarse_change
    assert fine_change / coarse_change < 0.35
    assert fine_change < 1e-3


def test_q_marching_contour_grid_refinement_reduces_independent_difference() -> None:
    coarse = _symmetric_q_result(
        ray_count=384,
        contour_point_count=768,
        grid_NR=101,
        grid_NZ=103,
        contour_flux_tolerance_hat=2e-7,
    )
    fine = _symmetric_q_result(ray_count=384, contour_point_count=768)
    assert coarse.success and fine.success
    assert (
        fine.maximum_ray_contour_relative_difference
        < coarse.maximum_ray_contour_relative_difference
    )
    assert fine.maximum_ray_contour_relative_difference < 1e-4
