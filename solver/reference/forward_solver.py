"""End-to-end normalized Solov'ev -> LCFS -> PF -> total-flux pipeline."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Mapping

import numpy as np

from solver.reference.coefficient_solver import (
    CoefficientSolution,
    solve_coefficients_numpy,
    solve_coefficients_sympy,
)
from solver.reference.coil_response import unit_response_matrix
from solver.reference.contour_geometry import Curve, resample_closed_curve
from solver.reference.diagnostics import CriticalPointDiagnostics, classify_critical_point
from solver.reference.flux_grid import AnalyticFluxGrid, evaluate_analytic_flux_grid
from solver.reference.io import ReferenceCase
from solver.reference.lcfs import LCFSResult, build_lcfs
from solver.reference.matching_surface import MatchingSurfaceResult, build_matching_surface
from solver.reference.pf_current_solver import PFCurrentSolution, matching_rhs, solve_pf_currents
from solver.reference.plasma_current import (
    PlasmaSource,
    build_nested_midpoint_source,
    build_tensor_trapezoid_source,
    plasma_flux_at_points,
)
from solver.reference.solovev_basis import flux
from solver.reference.total_flux import (
    FluxComponents,
    SurfaceFluxDiagnostics,
    compute_flux_components,
    evaluate_surface_flux,
)


@dataclass(frozen=True)
class ForwardEquilibrium:
    case: ReferenceCase
    coefficient_numpy: CoefficientSolution
    coefficient_sympy: CoefficientSolution
    maximum_coefficient_difference_hat: float
    axis_diagnostics: CriticalPointDiagnostics
    x_point_diagnostics: tuple[CriticalPointDiagnostics, ...]
    analytic_grid: AnalyticFluxGrid
    lcfs: LCFSResult
    matching_surface: MatchingSurfaceResult
    matching_points: Curve
    plasma_source: PlasmaSource
    pf_solution: PFCurrentSolution
    matching_validation: SurfaceFluxDiagnostics
    lcfs_validation: SurfaceFluxDiagnostics
    flux_components: FluxComponents
    elapsed_time_s: float
    stage_elapsed_time_s: Mapping[str, float]
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


def _timed(stage_times: dict[str, float], label: str, function, *args, **kwargs):
    start = time.perf_counter()
    value = function(*args, **kwargs)
    stage_times[label] = time.perf_counter() - start
    return value


def _build_source(case: ReferenceCase, lcfs: LCFSResult) -> PlasmaSource:
    settings = case.integration
    boundary = lcfs.exact_curve
    tolerance_R = 2.0 * settings.grid.dR_hat
    tolerance_Z = 2.0 * settings.grid.dZ_hat
    points = boundary.points_hat
    if (
        np.min(points[:, 0]) < settings.grid.R_min_hat - tolerance_R
        or np.max(points[:, 0]) > settings.grid.R_max_hat + tolerance_R
        or np.min(points[:, 1]) < settings.grid.Z_min_hat - tolerance_Z
        or np.max(points[:, 1]) > settings.grid.Z_max_hat + tolerance_Z
    ):
        raise ValueError("configured integration grid does not cover the validated LCFS")
    if settings.quadrature == "nested_midpoint":
        return build_nested_midpoint_source(
            case.problem,
            boundary,
            radial_count=settings.grid.NR,
            vertical_count=settings.grid.NZ,
            R_min_hat=settings.grid.R_min_hat,
            R_max_hat=settings.grid.R_max_hat,
        )
    return build_tensor_trapezoid_source(case.problem, boundary, settings.grid)


def solve_forward_equilibrium(case: ReferenceCase) -> ForwardEquilibrium:
    started = time.perf_counter()
    stage_times: dict[str, float] = {}
    settings = case.solver
    coefficient_keywords = {
        "condition_warning": settings.coefficient_condition_warning,
        "condition_failure": settings.coefficient_condition_failure,
        "residual_failure": settings.coefficient_relative_residual_failure,
    }
    coefficient_numpy = _timed(
        stage_times,
        "coefficient_numpy",
        solve_coefficients_numpy,
        case.problem,
        **coefficient_keywords,
    )
    coefficient_sympy = _timed(
        stage_times,
        "coefficient_sympy",
        solve_coefficients_sympy,
        case.problem,
        digits=settings.sympy_digits,
        **coefficient_keywords,
    )
    coefficient_difference = float(
        np.max(
            np.abs(
                coefficient_numpy.coefficients_hat
                - coefficient_sympy.coefficients_hat
            )
        )
    )
    axis_diagnostics = classify_critical_point(
        case.problem,
        coefficient_numpy,
        *case.problem.magnetic_axis,
        gradient_tolerance=settings.critical_gradient_failure,
    )
    x_diagnostics = tuple(
        classify_critical_point(
            case.problem,
            coefficient_numpy,
            *point,
            gradient_tolerance=settings.critical_gradient_failure,
        )
        for point in case.problem.x_points
    )
    analytic_grid = _timed(
        stage_times,
        "analytic_grid",
        evaluate_analytic_flux_grid,
        case.problem,
        coefficient_numpy,
        case.geometry.contour_grid,
    )
    lcfs = _timed(
        stage_times,
        "lcfs",
        build_lcfs,
        case.problem,
        coefficient_numpy,
        analytic_grid,
        guide_eta=case.geometry.lcfs_guide_eta,
        curve_point_count=case.geometry.canonical_curve_points,
        ray_count=case.geometry.ray_count,
    )

    def flux_function(R, Z):
        return flux(
            R,
            Z,
            case.problem.a_hat,
            case.problem.b_hat,
            coefficient_numpy.coefficients_hat,
            case.problem.basis_indices,
        )

    matching_surface = _timed(
        stage_times,
        "matching_surface",
        build_matching_surface,
        analytic_grid,
        flux_function,
        axis=case.problem.magnetic_axis,
        psi_axis_hat=lcfs.psi_axis_hat,
        psi_boundary_hat=lcfs.psi_boundary_hat,
        eta=case.geometry.matching_eta,
        curve_point_count=case.geometry.canonical_curve_points,
        ray_count=case.geometry.ray_count,
    )
    matching_points = resample_closed_curve(
        matching_surface.ray_curve, case.geometry.matching_point_count
    )
    plasma_source = _timed(stage_times, "plasma_source", _build_source, case, lcfs)
    matching_R = matching_points.points_hat[:, 0]
    matching_Z = matching_points.points_hat[:, 1]
    plasma_at_matching = _timed(
        stage_times,
        "matching_plasma_flux",
        plasma_flux_at_points,
        plasma_source,
        matching_R,
        matching_Z,
        epsilon_hat2=case.integration.green_epsilon_hat2,
        chunk_size=case.integration.chunk_size,
    )
    response_matrix = _timed(
        stage_times,
        "coil_response_matrix",
        unit_response_matrix,
        matching_R,
        matching_Z,
        case.filaments,
        case.current_groups,
    )
    flux_span = lcfs.psi_boundary_hat - lcfs.psi_axis_hat
    rhs = matching_rhs(matching_surface.psi_match_hat, plasma_at_matching)
    pf_solution = _timed(
        stage_times,
        "pf_current_solve",
        solve_pf_currents,
        response_matrix,
        rhs,
        flux_span_hat=flux_span,
        condition_warning=settings.pf_condition_warning,
        condition_failure=settings.pf_condition_failure,
        relative_residual_failure=settings.pf_relative_residual_failure,
    )
    matching_validation = _timed(
        stage_times,
        "dense_matching_validation",
        evaluate_surface_flux,
        "matching_surface_holdout",
        matching_surface.ray_curve,
        target_hat=matching_surface.psi_match_hat,
        flux_span_hat=flux_span,
        source=plasma_source,
        filaments=case.filaments,
        groups=case.current_groups,
        currents_hat=pf_solution.currents_hat,
        epsilon_hat2=case.integration.green_epsilon_hat2,
        chunk_size=case.integration.chunk_size,
    )
    lcfs_validation = _timed(
        stage_times,
        "lcfs_validation",
        evaluate_surface_flux,
        "lcfs",
        lcfs.exact_curve,
        target_hat=lcfs.psi_boundary_hat,
        flux_span_hat=flux_span,
        source=plasma_source,
        filaments=case.filaments,
        groups=case.current_groups,
        currents_hat=pf_solution.currents_hat,
        epsilon_hat2=case.integration.green_epsilon_hat2,
        chunk_size=case.integration.chunk_size,
    )
    flux_components = _timed(
        stage_times,
        "output_flux_grid",
        compute_flux_components,
        case.problem,
        coefficient_numpy,
        plasma_source,
        case.filaments,
        case.current_groups,
        pf_solution.currents_hat,
        lcfs.exact_curve,
        case.output_grid,
        epsilon_hat2=case.integration.green_epsilon_hat2,
        chunk_size=case.integration.chunk_size,
    )
    warnings = list(coefficient_numpy.warnings)
    warnings.extend(coefficient_sympy.warnings)
    warnings.extend(pf_solution.warnings)
    errors = list(pf_solution.errors)
    if not coefficient_numpy.success:
        errors.append("independent NumPy coefficient solve failed")
    if not coefficient_sympy.success:
        errors.append("high-precision SymPy coefficient solve failed")
    if coefficient_difference > settings.coefficient_agreement_absolute_failure:
        errors.append(
            "NumPy/SymPy coefficient disagreement "
            f"{coefficient_difference:.6g} exceeds threshold"
        )
    if not axis_diagnostics.stationary or axis_diagnostics.classification not in {
        "minimum",
        "maximum",
    }:
        errors.append("target magnetic axis failed stationary-extremum validation")
    for index, diagnostic in enumerate(x_diagnostics):
        if not diagnostic.stationary or diagnostic.classification != "saddle":
            errors.append(f"target X point {index} failed stationary-saddle validation")
    if matching_validation.maximum_relative_to_span > settings.surface_max_relative_failure:
        errors.append("dense matching-surface error exceeds configured relative threshold")
    if lcfs_validation.maximum_relative_to_span > settings.surface_max_relative_failure:
        errors.append("LCFS total-flux error exceeds configured relative threshold")
    interior_relative = (
        flux_components.maximum_interior_analytic_error_hat / abs(flux_span)
    )
    if interior_relative > settings.surface_max_relative_failure:
        errors.append("interior Green/analytic flux error exceeds configured relative threshold")
    if flux_components.maximum_decomposition_error_hat != 0.0:
        errors.append("total flux is not the exact stored plasma-plus-coil sum")
    if len(matching_surface.ray_curve.points_hat) <= len(matching_points.points_hat):
        warnings.append("dense matching validation does not contain more rows than the fit")
    success = not errors
    status = "success_with_warnings" if success and warnings else "success" if success else "failed_numerics"
    return ForwardEquilibrium(
        case=case,
        coefficient_numpy=coefficient_numpy,
        coefficient_sympy=coefficient_sympy,
        maximum_coefficient_difference_hat=coefficient_difference,
        axis_diagnostics=axis_diagnostics,
        x_point_diagnostics=x_diagnostics,
        analytic_grid=analytic_grid,
        lcfs=lcfs,
        matching_surface=matching_surface,
        matching_points=matching_points,
        plasma_source=plasma_source,
        pf_solution=pf_solution,
        matching_validation=matching_validation,
        lcfs_validation=lcfs_validation,
        flux_components=flux_components,
        elapsed_time_s=time.perf_counter() - started,
        stage_elapsed_time_s=dict(stage_times),
        success=success,
        status=status,
        warnings=tuple(dict.fromkeys(warnings)),
        errors=tuple(dict.fromkeys(errors)),
    )
