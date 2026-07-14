"""Construct and independently validate a gauge-invariant matching surface."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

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


@dataclass(frozen=True)
class MatchingSurfaceResult:
    eta: float
    psi_axis_hat: float
    psi_boundary_hat: float
    psi_match_hat: float
    contour_selection: ContourSelection
    contour_curve: Curve
    ray_curve: Curve
    comparison: CurveComparison


def matching_level(psi_axis_hat: float, psi_boundary_hat: float, eta: float) -> float:
    if not np.isfinite(eta) or not 0.0 < eta < 1.0:
        raise ValueError("matching eta must satisfy 0 < eta < 1")
    if not np.isfinite(psi_axis_hat) or not np.isfinite(psi_boundary_hat):
        raise ValueError("axis and boundary fluxes must be finite")
    if psi_axis_hat == psi_boundary_hat:
        raise ValueError("axis and boundary fluxes must differ")
    return psi_axis_hat + (1.0 - eta) * (psi_boundary_hat - psi_axis_hat)


def build_matching_surface(
    grid: AnalyticFluxGrid,
    flux_function,
    *,
    axis: tuple[float, float],
    psi_axis_hat: float,
    psi_boundary_hat: float,
    eta: float,
    curve_point_count: int = 512,
    ray_count: int = 360,
    expected_inner_R_hat: float | None = None,
    expected_outer_R_hat: float | None = None,
) -> MatchingSurfaceResult:
    level = matching_level(psi_axis_hat, psi_boundary_hat, eta)
    segments = extract_level_segments(grid.R_hat, grid.Z_hat, grid.psi_hat, level)
    grid_scale = float(np.hypot(grid.spec.dR_hat, grid.spec.dZ_hat))
    flux_scale = abs(psi_boundary_hat - psi_axis_hat)
    selection = select_physical_contour(
        segments,
        axis=axis,
        level_hat=level,
        flux_function=flux_function,
        closure_tolerance_hat=2.5 * grid_scale,
        flux_tolerance_hat=max(2.0e-8 * max(flux_scale, 1.0), 1.0e-12),
        midplane_tolerance_hat=2.5 * grid_scale,
        expected_inner_R_hat=expected_inner_R_hat,
        expected_outer_R_hat=expected_outer_R_hat,
    )
    contour_curve = resample_closed_curve(selection.selected_curve, curve_point_count)
    ray_curve = trace_flux_surface_by_rays(
        flux_function,
        axis=axis,
        level_hat=level,
        domain=(
            grid.spec.R_min_hat,
            grid.spec.R_max_hat,
            grid.spec.Z_min_hat,
            grid.spec.Z_max_hat,
        ),
        ray_count=ray_count,
        root_flux_tolerance_hat=max(1.0e-11 * max(flux_scale, 1.0), 2.0e-13),
    )
    comparison = compare_curves(contour_curve, ray_curve)
    return MatchingSurfaceResult(
        eta=eta,
        psi_axis_hat=psi_axis_hat,
        psi_boundary_hat=psi_boundary_hat,
        psi_match_hat=level,
        contour_selection=selection,
        contour_curve=contour_curve,
        ray_curve=ray_curve,
        comparison=comparison,
    )

