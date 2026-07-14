"""Validated LCFS reconstruction around a limiting analytic saddle."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from solver.reference.coefficient_solver import CoefficientProblem, CoefficientSolution
from solver.reference.contour_geometry import (
    ContourSelection,
    Curve,
    CurveComparison,
    compare_curves,
    extract_level_segments,
    resample_closed_curve,
    select_physical_contour,
    trace_flux_surface_by_rays,
)
from solver.reference.flux_grid import AnalyticFluxGrid
from solver.reference.solovev_basis import flux


@dataclass(frozen=True)
class LCFSResult:
    psi_axis_hat: float
    psi_boundary_hat: float
    guide_eta: float
    guide_level_hat: float
    guide_selection: ContourSelection
    guide_curve: Curve
    exact_curve: Curve
    guide_exact_comparison: CurveComparison
    required_x_points: tuple[tuple[float, float], ...]
    maximum_exact_flux_error_hat: float
    maximum_x_distance_hat: float


def build_lcfs(
    problem: CoefficientProblem,
    solution: CoefficientSolution,
    grid: AnalyticFluxGrid,
    *,
    guide_eta: float = 1.0e-8,
    curve_point_count: int = 512,
    ray_count: int = 360,
) -> LCFSResult:
    if not 0.0 < guide_eta < 1.0:
        raise ValueError("LCFS guide eta must satisfy 0 < eta < 1")

    def flux_function(R, Z):
        return flux(
            R,
            Z,
            problem.a_hat,
            problem.b_hat,
            solution.coefficients_hat,
            problem.basis_indices,
        )

    psi_axis = float(flux_function(*problem.magnetic_axis))
    limiting_x = problem.x_points[problem.limiting_x_point_index]
    psi_boundary = float(flux_function(*limiting_x))
    flux_span = abs(psi_boundary - psi_axis)
    if flux_span <= np.finfo(float).eps:
        raise ValueError("axis and limiting-X fluxes are indistinguishable")
    guide_level = psi_axis + (1.0 - guide_eta) * (psi_boundary - psi_axis)
    segments = extract_level_segments(grid.R_hat, grid.Z_hat, grid.psi_hat, guide_level)
    grid_scale = float(np.hypot(grid.spec.dR_hat, grid.spec.dZ_hat))
    guide_selection = select_physical_contour(
        segments,
        axis=problem.magnetic_axis,
        level_hat=guide_level,
        flux_function=flux_function,
        closure_tolerance_hat=2.5 * grid_scale,
        flux_tolerance_hat=max(2.0e-8, 2.0e-4 * flux_span),
        midplane_tolerance_hat=2.5 * grid_scale,
    )
    guide_curve = resample_closed_curve(guide_selection.selected_curve, curve_point_count)
    x_flux_tolerance = max(1.0e-11, 1.0e-7 * flux_span)
    required_x_points = tuple(
        point
        for point in problem.x_points
        if abs(float(flux_function(*point)) - psi_boundary) <= x_flux_tolerance
    )
    exact_curve = trace_flux_surface_by_rays(
        flux_function,
        axis=problem.magnetic_axis,
        level_hat=psi_boundary,
        domain=(
            grid.spec.R_min_hat,
            grid.spec.R_max_hat,
            grid.spec.Z_min_hat,
            grid.spec.Z_max_hat,
        ),
        ray_count=ray_count,
        bracket_samples=512,
        root_flux_tolerance_hat=max(5.0e-11, 1.0e-7 * flux_span),
        required_points=required_x_points,
    )
    # Do not linearly resample the exact separatrix: interpolation between two
    # exact roots moves off the nonlinear flux surface, most visibly near a
    # saddle. The ray curve already has deterministic angular sampling and exact
    # required X points. Arc-length resampling is reserved for strictly interior
    # matching surfaces and comparison-only diagnostics.
    exact_values = np.asarray(
        flux_function(exact_curve.points_hat[:, 0], exact_curve.points_hat[:, 1])
    )
    maximum_flux_error = float(np.max(np.abs(exact_values - psi_boundary)))
    x_distances = [
        float(np.min(np.linalg.norm(exact_curve.points_hat - np.asarray(point), axis=1)))
        for point in required_x_points
    ]
    maximum_x_distance = max(x_distances, default=0.0)
    comparison = compare_curves(guide_curve, exact_curve)
    return LCFSResult(
        psi_axis_hat=psi_axis,
        psi_boundary_hat=psi_boundary,
        guide_eta=guide_eta,
        guide_level_hat=guide_level,
        guide_selection=guide_selection,
        guide_curve=guide_curve,
        exact_curve=exact_curve,
        guide_exact_comparison=comparison,
        required_x_points=required_x_points,
        maximum_exact_flux_error_hat=maximum_flux_error,
        maximum_x_distance_hat=maximum_x_distance,
    )
