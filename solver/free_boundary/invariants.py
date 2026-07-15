"""Two-path continuum current invariant for the analytic starting domain."""

from __future__ import annotations

import numpy as np
from scipy.optimize import brentq, minimize_scalar

from solver.free_boundary.model import AnchorCurrentInvariant, readonly
from solver.reference.contour_geometry import trace_flux_surface_by_rays
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.solovev_basis import derivative, flux


def _flux_function(result: ForwardEquilibrium):
    problem = result.case.problem
    coefficients = result.coefficient_numpy.coefficients_hat

    def value(R, Z):
        return flux(
            R,
            Z,
            problem.a_hat,
            problem.b_hat,
            coefficients,
            problem.basis_indices,
        )

    return value


def _ray_curve(result: ForwardEquilibrium, count: int):
    grid = result.case.geometry.contour_grid
    return trace_flux_surface_by_rays(
        _flux_function(result),
        axis=result.case.problem.magnetic_axis,
        level_hat=result.lcfs.psi_boundary_hat,
        domain=(
            grid.R_min_hat,
            grid.R_max_hat,
            grid.Z_min_hat,
            grid.Z_max_hat,
        ),
        ray_count=count,
        bracket_samples=max(384, count // 2),
        root_flux_tolerance_hat=2.0e-12,
        required_points=(),
    )


def _polar_area_current(
    result: ForwardEquilibrium, ray_count: int, radial_order: int
) -> float:
    curve = _ray_curve(result, ray_count)
    axis = np.asarray(result.case.problem.magnetic_axis, dtype=np.float64)
    vectors = curve.points_hat - axis
    angles = np.mod(np.arctan2(vectors[:, 1], vectors[:, 0]), 2.0 * np.pi)
    radii = np.linalg.norm(vectors, axis=1)
    order = np.argsort(angles)
    angles = angles[order]
    radii = radii[order]
    nodes, weights = np.polynomial.legendre.leggauss(radial_order)
    inner = np.empty(len(angles), dtype=np.float64)
    a_hat = result.case.problem.a_hat
    b_hat = result.case.problem.b_hat
    for index, (theta, outer_radius) in enumerate(zip(angles, radii, strict=True)):
        radial = 0.5 * outer_radius * (nodes + 1.0)
        radial_weights = 0.5 * outer_radius * weights
        R = axis[0] + radial * np.cos(theta)
        current = -a_hat * R - b_hat / R
        inner[index] = float(np.sum(radial_weights * radial * current))
    next_angles = np.r_[angles[1:], angles[0] + 2.0 * np.pi]
    next_inner = np.r_[inner[1:], inner[0]]
    return float(np.sum(0.5 * (inner + next_inner) * (next_angles - angles)))


def _domain_ray_limit(result: ForwardEquilibrium, theta: float) -> float:
    axis_R, axis_Z = result.case.problem.magnetic_axis
    grid = result.case.geometry.contour_grid
    cosine = float(np.cos(theta))
    sine = float(np.sin(theta))
    limits: list[float] = []
    if cosine > 0.0:
        limits.append((grid.R_max_hat - axis_R) / cosine)
    elif cosine < 0.0:
        limits.append((grid.R_min_hat - axis_R) / cosine)
    if sine > 0.0:
        limits.append((grid.Z_max_hat - axis_Z) / sine)
    elif sine < 0.0:
        limits.append((grid.Z_min_hat - axis_Z) / sine)
    return min(value for value in limits if value > 0.0) * (1.0 - 1.0e-12)


def _ray_radius(result: ForwardEquilibrium, theta: float) -> float:
    value = _flux_function(result)
    axis_R, axis_Z = result.case.problem.magnetic_axis
    cosine = float(np.cos(theta))
    sine = float(np.sin(theta))
    maximum = _domain_ray_limit(result, theta)
    radii = np.linspace(0.0, maximum, 384)
    samples = np.asarray(
        value(axis_R + radii * cosine, axis_Z + radii * sine), dtype=np.float64
    ) - result.lcfs.psi_boundary_hat
    changes = np.flatnonzero(samples[:-1] * samples[1:] < 0.0)

    def scalar(radius: float) -> float:
        return float(
            value(axis_R + radius * cosine, axis_Z + radius * sine)
            - result.lcfs.psi_boundary_hat
        )

    if changes.size:
        index = int(changes[0])
        return float(brentq(scalar, radii[index], radii[index + 1], xtol=1.0e-14))
    nearest = int(np.argmin(np.abs(samples[1:]))) + 1
    lower = float(radii[max(1, nearest - 2)])
    upper = float(radii[min(len(radii) - 1, nearest + 2)])
    minimum = minimize_scalar(
        lambda radius: abs(scalar(float(radius))),
        bounds=(lower, upper),
        method="bounded",
        options={"xatol": 1.0e-14},
    )
    if not minimum.success or minimum.fun > 2.0e-11:
        raise ValueError(f"no_separatrix:invariant_ray:{theta:.17g}")
    return float(minimum.x)


def _green_theorem_current(result: ForwardEquilibrium, panel_count: int) -> float:
    # This path does not polygonize the boundary. It evaluates the Green-theorem
    # line integral directly in polar angle, obtaining dr/dtheta by implicit
    # differentiation of the analytic flux surface.
    base = np.linspace(0.0, 2.0 * np.pi, panel_count + 1)
    x_angles = [
        float(
            np.mod(
                np.arctan2(
                    point[1] - result.case.problem.magnetic_axis[1],
                    point[0] - result.case.problem.magnetic_axis[0],
                ),
                2.0 * np.pi,
            )
        )
        for point in result.case.problem.x_points
    ]
    edges = np.array(sorted(set(base.tolist() + x_angles + [2.0 * np.pi])))
    nodes, weights = np.polynomial.legendre.leggauss(8)
    problem = result.case.problem
    coefficients = result.coefficient_numpy.coefficients_hat
    axis_R, axis_Z = problem.magnetic_axis
    total = 0.0
    for lower, upper in zip(edges[:-1], edges[1:], strict=True):
        angles = 0.5 * (lower + upper) + 0.5 * (upper - lower) * nodes
        values = np.empty(len(angles), dtype=np.float64)
        for index, theta in enumerate(angles):
            radius = _ray_radius(result, float(theta))
            cosine = float(np.cos(theta))
            sine = float(np.sin(theta))
            R = axis_R + radius * cosine
            Z = axis_Z + radius * sine
            psi_R = float(
                derivative(
                    "dR",
                    R,
                    Z,
                    problem.a_hat,
                    problem.b_hat,
                    coefficients,
                    problem.basis_indices,
                )
            )
            psi_Z = float(
                derivative(
                    "dZ",
                    R,
                    Z,
                    problem.a_hat,
                    problem.b_hat,
                    coefficients,
                    problem.basis_indices,
                )
            )
            denominator = psi_R * cosine + psi_Z * sine
            if abs(denominator) <= 1.0e-15:
                raise ValueError("conditioning_failure:invariant_boundary_tangent")
            radius_derivative = radius * (
                psi_R * sine - psi_Z * cosine
            ) / denominator
            dZ_dtheta = radius_derivative * sine + radius * cosine
            potential = -0.5 * problem.a_hat * R**2 - problem.b_hat * np.log(R)
            values[index] = potential * dZ_dtheta
        total += 0.5 * (upper - lower) * float(np.sum(weights * values))
    return float(total)


def _relative_change(first: float, second: float) -> float:
    return abs(second - first) / max(abs(second), np.finfo(float).tiny)


def compute_anchor_current(
    result: ForwardEquilibrium,
    *,
    ray_counts_a: tuple[int, ...] = (512, 1024, 2048),
    ray_counts_b: tuple[int, ...] = (32, 64, 128),
    radial_order: int = 32,
    maximum_relative_tolerance: float = 1.0e-6,
    legacy_grid_value_hat: float = -0.001393060238262845,
) -> AnchorCurrentInvariant:
    if not result.success:
        raise ValueError("cannot compute an invariant from a failed forward result")
    if len(ray_counts_a) < 2 or len(ray_counts_b) < 2:
        raise ValueError("each invariant path requires at least two refinements")
    values_a = np.array(
        [_polar_area_current(result, count, radial_order) for count in ray_counts_a],
        dtype=np.float64,
    )
    values_b = np.array(
        [_green_theorem_current(result, count) for count in ray_counts_b],
        dtype=np.float64,
    )
    change_a = _relative_change(values_a[-2], values_a[-1])
    change_b = _relative_change(values_b[-2], values_b[-1])
    difference = _relative_change(values_a[-1], values_b[-1])
    resolved = float(0.5 * (values_a[-1] + values_b[-1]))
    legacy_difference = _relative_change(legacy_grid_value_hat, resolved)
    errors: list[str] = []
    if change_a > maximum_relative_tolerance:
        errors.append("area/ray invariant did not converge")
    if change_b > maximum_relative_tolerance:
        errors.append("Green-theorem invariant did not converge")
    if difference > maximum_relative_tolerance:
        errors.append("independent invariant paths disagree")
    if np.sign(resolved) != np.sign(legacy_grid_value_hat):
        errors.append("resolved and legacy current signs disagree")
    return AnchorCurrentInvariant(
        method_a="independent_polar_area_gauss",
        method_b="independent_green_theorem_implicit_boundary_moments",
        ray_counts_a=ray_counts_a,
        ray_counts_b=ray_counts_b,
        values_a_hat=readonly(values_a),
        values_b_hat=readonly(values_b),
        final_value_a_hat=float(values_a[-1]),
        final_value_b_hat=float(values_b[-1]),
        resolved_value_hat=resolved,
        final_refinement_relative_change_a=change_a,
        final_refinement_relative_change_b=change_b,
        method_relative_difference=difference,
        legacy_grid_value_hat=legacy_grid_value_hat,
        legacy_relative_difference=legacy_difference,
        maximum_relative_tolerance=maximum_relative_tolerance,
        success=not errors,
        status="success" if not errors else "failed_validation",
        errors=tuple(errors),
    )
