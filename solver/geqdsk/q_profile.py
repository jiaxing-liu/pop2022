"""Validated signed safety-factor profile on analytic Solov'ev surfaces."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.reference.contour_geometry import (
    Curve,
    compare_curves,
    extract_level_segments,
    resample_closed_curve,
    select_physical_contour,
    signed_area,
    trace_flux_surface_by_rays,
    without_duplicate_endpoint,
)
from solver.reference.flux_grid import AnalyticFluxGrid
from solver.reference.units import PhysicalScale, TWO_PI


FloatArray = NDArray[np.float64]
ScalarField = Callable[[FloatArray, FloatArray], ArrayLike]
BOUNDARY_METHODS = frozenset({"hold_last_valid", "linear_last_n"})


@dataclass(frozen=True)
class QProfileSettings:
    ray_count: int
    ray_bracket_samples: int
    contour_point_count: int
    segment_quadrature_order: int
    validation_fractions: tuple[float, ...]
    root_flux_tolerance_hat: float
    contour_flux_tolerance_hat: float
    minimum_gradient_hat: float
    method_relative_tolerance: float
    axis_first_relative_tolerance: float
    maximum_adjacent_relative_jump: float
    boundary_extrapolation: str
    boundary_fit_count: int

    def __post_init__(self) -> None:
        if self.ray_count < 32 or self.ray_bracket_samples < 32:
            raise ValueError("q ray_count and ray_bracket_samples must be at least 32")
        if self.contour_point_count < 32:
            raise ValueError("q contour_point_count must be at least 32")
        if not 2 <= self.segment_quadrature_order <= 16:
            raise ValueError("q segment_quadrature_order must lie in [2,16]")
        if not self.validation_fractions:
            raise ValueError("q validation_fractions cannot be empty")
        if any(
            not np.isfinite(value) or not 0.0 < value < 1.0
            for value in self.validation_fractions
        ):
            raise ValueError("q validation fractions must be finite and strictly interior")
        if len(set(self.validation_fractions)) != len(self.validation_fractions):
            raise ValueError("q validation fractions must be unique")
        positive = (
            self.root_flux_tolerance_hat,
            self.contour_flux_tolerance_hat,
            self.minimum_gradient_hat,
            self.method_relative_tolerance,
            self.axis_first_relative_tolerance,
            self.maximum_adjacent_relative_jump,
        )
        if not all(np.isfinite(value) and value > 0.0 for value in positive):
            raise ValueError("all q tolerances must be finite and positive")
        if self.boundary_extrapolation not in BOUNDARY_METHODS:
            raise ValueError(
                f"q boundary_extrapolation must be one of {sorted(BOUNDARY_METHODS)}"
            )
        if self.boundary_fit_count < 2:
            raise ValueError("q boundary_fit_count must be at least two")


@dataclass(frozen=True)
class QSurfaceDiagnostics:
    profile_index: int
    normalized_flux_fraction: float
    psi_hat: float
    q_ray_arclength: float
    q_ray_fieldline: float
    ray_formula_relative_difference: float
    minimum_gradient_hat: float
    q_contour_arclength: float | None
    q_contour_fieldline: float | None
    contour_formula_relative_difference: float | None
    ray_contour_relative_difference: float | None
    ray_contour_maximum_distance_hat: float | None


@dataclass(frozen=True)
class QProfileResult:
    psi_hat: FloatArray
    qpsi: FloatArray
    flux_orientation: int
    q_axis: float
    q_boundary: float
    boundary_method: str
    last_direct_profile_index: int
    maximum_formula_relative_difference: float
    maximum_ray_contour_relative_difference: float
    axis_first_relative_difference: float
    maximum_adjacent_relative_jump: float
    surfaces: tuple[QSurfaceDiagnostics, ...]
    elapsed_time_s: float
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.psi_hat.ndim != 1 or self.qpsi.shape != self.psi_hat.shape:
            raise ValueError("Q profile psi/q arrays must be equal-length vectors")
        if not np.all(np.isfinite(self.psi_hat)) or not np.all(np.isfinite(self.qpsi)):
            raise ValueError("Q profile contains NaN or Inf")


def axis_q_from_hessian(
    *,
    axis_R_hat: float,
    f_axis_hat: float,
    psi_RR_hat: float,
    psi_RZ_hat: float,
    psi_ZZ_hat: float,
    flux_orientation: int,
) -> float:
    """Return the signed elliptic-axis limit of q."""

    values = np.array(
        [axis_R_hat, f_axis_hat, psi_RR_hat, psi_RZ_hat, psi_ZZ_hat],
        dtype=np.float64,
    )
    if not np.all(np.isfinite(values)) or axis_R_hat <= 0.0:
        raise ValueError("axis q inputs must be finite with R_axis > 0")
    if flux_orientation not in (-1, 1):
        raise ValueError("flux_orientation must be -1 or +1")
    determinant = psi_RR_hat * psi_ZZ_hat - psi_RZ_hat**2
    if determinant <= 0.0:
        raise ValueError("magnetic-axis Hessian must be definite for q-axis limit")
    trace = psi_RR_hat + psi_ZZ_hat
    if int(np.sign(trace)) != flux_orientation:
        raise ValueError(
            "axis Hessian extremum orientation disagrees with boundary-axis flux sign"
        )
    return float(
        flux_orientation * f_axis_hat / (axis_R_hat * np.sqrt(determinant))
    )


def integrate_q_on_curve(
    curve: Curve,
    *,
    f_hat: float,
    dpsi_dR_hat: ScalarField,
    dpsi_dZ_hat: ScalarField,
    flux_orientation: int,
    segment_quadrature_order: int,
    minimum_gradient_hat: float,
) -> tuple[float, float, float]:
    """Evaluate q by arclength and independent field-line-increment forms."""

    if not np.isfinite(f_hat):
        raise ValueError("F on q surface must be finite")
    if flux_orientation not in (-1, 1):
        raise ValueError("flux_orientation must be -1 or +1")
    if not 2 <= segment_quadrature_order <= 16:
        raise ValueError("segment_quadrature_order must lie in [2,16]")
    if not np.isfinite(minimum_gradient_hat) or minimum_gradient_hat <= 0.0:
        raise ValueError("minimum_gradient_hat must be finite and positive")
    points = without_duplicate_endpoint(curve.points_hat)
    if signed_area(points) <= 0.0:
        raise ValueError("q integration requires a counter-clockwise canonical curve")
    closed = np.vstack((points, points[0]))
    delta = np.diff(closed, axis=0)
    segment_length = np.linalg.norm(delta, axis=1)
    if np.any(segment_length == 0.0):
        raise ValueError("q curve contains a zero-length segment")
    nodes, weights = np.polynomial.legendre.leggauss(segment_quadrature_order)
    fractions = 0.5 * (nodes + 1.0)
    quadrature_weights = 0.5 * weights
    R = closed[:-1, 0, None] + delta[:, 0, None] * fractions[None, :]
    Z = closed[:-1, 1, None] + delta[:, 1, None] * fractions[None, :]
    psi_R = np.asarray(dpsi_dR_hat(R, Z), dtype=np.float64)
    psi_Z = np.asarray(dpsi_dZ_hat(R, Z), dtype=np.float64)
    if psi_R.shape != R.shape or psi_Z.shape != R.shape:
        raise ValueError("q flux derivative functions must preserve curve shape")
    gradient = np.hypot(psi_R, psi_Z)
    if not np.all(np.isfinite(gradient)) or np.any(R <= 0.0):
        raise ValueError("q surface derivative evaluation is nonfinite or has R <= 0")
    minimum_gradient = float(np.min(gradient))
    if minimum_gradient < minimum_gradient_hat:
        raise ValueError(
            f"q surface gradient {minimum_gradient:.6g} is below configured minimum"
        )

    arclength_integral = float(
        np.sum(
            quadrature_weights[None, :]
            * f_hat
            / (R * gradient)
            * segment_length[:, None]
        )
    )
    q_arclength = flux_orientation * arclength_integral / TWO_PI

    B_R = -psi_Z / R
    B_Z = psi_R / R
    B_p_squared = B_R**2 + B_Z**2
    lambda_per_parameter = (
        delta[:, 0, None] * B_R + delta[:, 1, None] * B_Z
    ) / B_p_squared
    toroidal_advance = float(
        np.sum(
            quadrature_weights[None, :]
            * lambda_per_parameter
            * f_hat
            / R**2
        )
    )
    q_fieldline = toroidal_advance / TWO_PI
    return float(q_arclength), float(q_fieldline), minimum_gradient


def _relative_difference(first: float, second: float) -> float:
    return abs(first - second) / max(abs(first), abs(second), np.finfo(float).tiny)


def build_q_profile(
    *,
    grid: AnalyticFluxGrid,
    flux_function: ScalarField,
    dpsi_dR_hat: ScalarField,
    dpsi_dZ_hat: ScalarField,
    axis: tuple[float, float],
    psi_axis_hat: float,
    psi_boundary_hat: float,
    axis_hessian_hat: ArrayLike,
    fpol_m_t: ArrayLike,
    scale: PhysicalScale,
    settings: QProfileSettings,
) -> QProfileResult:
    """Build QPSI from axis through the last interior surface and extrapolate boundary."""

    started = time.perf_counter()
    fpol = np.asarray(fpol_m_t, dtype=np.float64)
    if fpol.ndim != 1 or len(fpol) < 5 or not np.all(np.isfinite(fpol)):
        raise ValueError("q F profile must be a finite vector with at least five points")
    if not np.isfinite(psi_axis_hat) or not np.isfinite(psi_boundary_hat):
        raise ValueError("q axis and boundary fluxes must be finite")
    if psi_axis_hat == psi_boundary_hat:
        raise ValueError("q axis and boundary fluxes must differ")
    hessian = np.asarray(axis_hessian_hat, dtype=np.float64)
    if hessian.shape != (2, 2) or not np.all(np.isfinite(hessian)):
        raise ValueError("axis_hessian_hat must be a finite 2x2 array")
    if not np.allclose(hessian, hessian.T, rtol=0.0, atol=1e-13):
        raise ValueError("axis_hessian_hat must be symmetric")
    flux_orientation = int(np.sign(psi_boundary_hat - psi_axis_hat))
    f_hat = np.asarray(scale.f_to_hat(fpol), dtype=np.float64)
    expected_q_signs = flux_orientation * np.sign(f_hat)
    if np.any(expected_q_signs == 0.0) or np.any(expected_q_signs != expected_q_signs[0]):
        raise ValueError("F crosses zero or changes branch across the q profile")
    nw = len(f_hat)
    fractions = np.linspace(0.0, 1.0, nw)
    psi = psi_axis_hat + fractions * (psi_boundary_hat - psi_axis_hat)
    q = np.empty(nw, dtype=np.float64)
    q[0] = axis_q_from_hessian(
        axis_R_hat=float(axis[0]),
        f_axis_hat=float(f_hat[0]),
        psi_RR_hat=float(hessian[0, 0]),
        psi_RZ_hat=float(hessian[0, 1]),
        psi_ZZ_hat=float(hessian[1, 1]),
        flux_orientation=flux_orientation,
    )
    validation_indices = {
        min(max(int(round(fraction * (nw - 1))), 1), nw - 2)
        for fraction in settings.validation_fractions
    }
    domain = (
        grid.spec.R_min_hat,
        grid.spec.R_max_hat,
        grid.spec.Z_min_hat,
        grid.spec.Z_max_hat,
    )
    grid_scale = float(np.hypot(grid.spec.dR_hat, grid.spec.dZ_hat))
    diagnostics: list[QSurfaceDiagnostics] = []
    formula_differences: list[float] = []
    geometry_differences: list[float] = []
    errors: list[str] = []
    warnings: list[str] = []

    for index in range(1, nw - 1):
        level = float(psi[index])
        ray_curve = trace_flux_surface_by_rays(
            flux_function,
            axis=axis,
            level_hat=level,
            domain=domain,
            ray_count=settings.ray_count,
            bracket_samples=settings.ray_bracket_samples,
            root_flux_tolerance_hat=settings.root_flux_tolerance_hat,
        )
        q_ray, q_fieldline, minimum_gradient = integrate_q_on_curve(
            ray_curve,
            f_hat=float(f_hat[index]),
            dpsi_dR_hat=dpsi_dR_hat,
            dpsi_dZ_hat=dpsi_dZ_hat,
            flux_orientation=flux_orientation,
            segment_quadrature_order=settings.segment_quadrature_order,
            minimum_gradient_hat=settings.minimum_gradient_hat,
        )
        q[index] = q_ray
        formula_difference = _relative_difference(q_ray, q_fieldline)
        formula_differences.append(formula_difference)
        q_contour: float | None = None
        q_contour_fieldline: float | None = None
        contour_formula_difference: float | None = None
        ray_contour_difference: float | None = None
        curve_distance: float | None = None
        if index in validation_indices:
            segments = extract_level_segments(
                grid.R_hat, grid.Z_hat, grid.psi_hat, level
            )
            selection = select_physical_contour(
                segments,
                axis=axis,
                level_hat=level,
                flux_function=flux_function,
                closure_tolerance_hat=2.5 * grid_scale,
                flux_tolerance_hat=settings.contour_flux_tolerance_hat,
                midplane_tolerance_hat=2.5 * grid_scale,
            )
            contour_curve = resample_closed_curve(
                selection.selected_curve, settings.contour_point_count
            )
            q_contour, q_contour_fieldline, _ = integrate_q_on_curve(
                contour_curve,
                f_hat=float(f_hat[index]),
                dpsi_dR_hat=dpsi_dR_hat,
                dpsi_dZ_hat=dpsi_dZ_hat,
                flux_orientation=flux_orientation,
                segment_quadrature_order=settings.segment_quadrature_order,
                minimum_gradient_hat=settings.minimum_gradient_hat,
            )
            contour_formula_difference = _relative_difference(
                q_contour, q_contour_fieldline
            )
            ray_contour_difference = _relative_difference(q_ray, q_contour)
            comparison = compare_curves(
                ray_curve, contour_curve, sample_count=settings.contour_point_count
            )
            curve_distance = comparison.maximum_bidirectional_distance_hat
            formula_differences.append(contour_formula_difference)
            geometry_differences.append(ray_contour_difference)
        diagnostics.append(
            QSurfaceDiagnostics(
                profile_index=index,
                normalized_flux_fraction=float(fractions[index]),
                psi_hat=level,
                q_ray_arclength=q_ray,
                q_ray_fieldline=q_fieldline,
                ray_formula_relative_difference=formula_difference,
                minimum_gradient_hat=minimum_gradient,
                q_contour_arclength=q_contour,
                q_contour_fieldline=q_contour_fieldline,
                contour_formula_relative_difference=contour_formula_difference,
                ray_contour_relative_difference=ray_contour_difference,
                ray_contour_maximum_distance_hat=curve_distance,
            )
        )

    if settings.boundary_extrapolation == "hold_last_valid":
        q[-1] = q[-2]
    else:
        count = min(settings.boundary_fit_count, nw - 2)
        coefficients = np.polyfit(fractions[-count - 1 : -1], q[-count - 1 : -1], 1)
        q[-1] = float(np.polyval(coefficients, 1.0))
    if not np.isfinite(q[-1]) or np.sign(q[-1]) != expected_q_signs[-1]:
        errors.append("boundary q extrapolation is nonfinite or changes q sign")

    maximum_formula_difference = max(formula_differences, default=0.0)
    maximum_geometry_difference = max(geometry_differences, default=0.0)
    if maximum_formula_difference > settings.method_relative_tolerance:
        errors.append("q arclength and field-line formulations disagree")
    if maximum_geometry_difference > settings.method_relative_tolerance:
        errors.append("q ray and marching-contour integrations disagree")
    axis_first_difference = _relative_difference(q[0], q[1])
    if axis_first_difference > settings.axis_first_relative_tolerance:
        errors.append("q first interior surface does not approach the Hessian axis limit")
    jumps = np.abs(np.diff(q)) / np.maximum(
        np.maximum(np.abs(q[:-1]), np.abs(q[1:])), np.finfo(float).tiny
    )
    maximum_jump = float(np.max(jumps))
    if maximum_jump > settings.maximum_adjacent_relative_jump:
        errors.append("q profile has an excessive adjacent-point jump")
    if np.any(np.sign(q) != expected_q_signs):
        errors.append("q sign is inconsistent with F branch and flux orientation")
    if settings.boundary_extrapolation == "hold_last_valid":
        warnings.append(
            "QPSI boundary value holds the last strictly interior surface; "
            "the X-point separatrix is not integrated directly"
        )
    else:
        warnings.append(
            "QPSI boundary value is a linear extrapolation from strictly interior surfaces; "
            "the X-point separatrix is not integrated directly"
        )
    success = not errors
    return QProfileResult(
        psi_hat=psi,
        qpsi=q,
        flux_orientation=flux_orientation,
        q_axis=float(q[0]),
        q_boundary=float(q[-1]),
        boundary_method=settings.boundary_extrapolation,
        last_direct_profile_index=nw - 2,
        maximum_formula_relative_difference=maximum_formula_difference,
        maximum_ray_contour_relative_difference=maximum_geometry_difference,
        axis_first_relative_difference=axis_first_difference,
        maximum_adjacent_relative_jump=maximum_jump,
        surfaces=tuple(diagnostics),
        elapsed_time_s=time.perf_counter() - started,
        success=success,
        status="success_with_warnings" if success else "failed_validation",
        warnings=tuple(warnings),
        errors=tuple(errors),
    )
