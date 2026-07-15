"""Independent M6 mesh/path/case qualification helpers."""

from __future__ import annotations

import numpy as np

from solver.free_boundary.invariants import _polar_area_current, _ray_curve
from solver.free_boundary.model import AnchorCurrentInvariant, readonly
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.plasma_current import vertical_intersections


def _polygon_vertical_current(
    result: ForwardEquilibrium,
    ray_count: int,
    *,
    radial_order: int,
) -> float:
    """Integrate J directly through vertical polygon slices.

    This path neither uses the polar Jacobian nor Green-theorem cancellation.
    Vertex-R panel splitting makes each polygon intersection branch smooth.
    """

    points = _ray_curve(result, ray_count).points_hat
    edges = np.unique(points[:, 0])
    nodes, weights = np.polynomial.legendre.leggauss(radial_order)
    a_hat = result.case.problem.a_hat
    b_hat = result.case.problem.b_hat
    total = 0.0
    for lower, upper in zip(edges[:-1], edges[1:], strict=True):
        if upper - lower <= 64.0 * np.finfo(float).eps * max(1.0, abs(lower), abs(upper)):
            continue
        samples = 0.5 * (lower + upper) + 0.5 * (upper - lower) * nodes
        sample_weights = 0.5 * (upper - lower) * weights
        for R_hat, weight in zip(samples, sample_weights, strict=True):
            intersections = vertical_intersections(points, float(R_hat))
            if len(intersections) % 2:
                raise ValueError("ambiguous_topology:qualified_invariant_vertical_slice")
            height = sum(
                high - low
                for low, high in zip(intersections[0::2], intersections[1::2], strict=True)
            )
            total += weight * height * (-a_hat * R_hat - b_hat / R_hat)
    return float(total)


def _richardson_second_order(previous: float, final: float) -> float:
    return float((4.0 * final - previous) / 3.0)


def _relative(first: float, second: float) -> float:
    return abs(first - second) / max(abs(first), abs(second), np.finfo(float).tiny)


def compute_qualified_anchor_current(
    result: ForwardEquilibrium,
    *,
    ray_counts: tuple[int, ...] = (1024, 2048, 4096),
    polar_radial_order: int = 32,
    vertical_radial_order: int = 8,
    maximum_relative_tolerance: float = 1.0e-6,
) -> AnchorCurrentInvariant:
    """M6 multi-case continuum current with two extrapolated direct integrals."""

    if not result.success:
        raise ValueError("cannot qualify current for a failed forward result")
    if len(ray_counts) < 3 or any(
        not isinstance(value, int) or value < 128 for value in ray_counts
    ):
        raise ValueError("qualified current requires at least three integer ray counts")
    if any(second != 2 * first for first, second in zip(ray_counts[:-1], ray_counts[1:], strict=True)):
        raise ValueError("qualified current ray counts must double")
    if not np.isfinite(maximum_relative_tolerance) or maximum_relative_tolerance <= 0.0:
        raise ValueError("qualified current tolerance must be finite and positive")
    values_a = np.array(
        [
            _polar_area_current(result, count, polar_radial_order)
            for count in ray_counts
        ],
        dtype=np.float64,
    )
    values_b = np.array(
        [
            _polygon_vertical_current(
                result, count, radial_order=vertical_radial_order
            )
            for count in ray_counts
        ],
        dtype=np.float64,
    )
    extrapolated_a = _richardson_second_order(values_a[-2], values_a[-1])
    extrapolated_b = _richardson_second_order(values_b[-2], values_b[-1])
    change_a = _relative(extrapolated_a, values_a[-1])
    change_b = _relative(extrapolated_b, values_b[-1])
    difference = _relative(extrapolated_a, extrapolated_b)
    resolved = 0.5 * (extrapolated_a + extrapolated_b)
    legacy = float(result.plasma_source.plasma_current_hat)
    errors: list[str] = []
    if change_a > maximum_relative_tolerance:
        errors.append("qualified polar invariant did not converge")
    if change_b > maximum_relative_tolerance:
        errors.append("qualified vertical invariant did not converge")
    if difference > maximum_relative_tolerance:
        errors.append("qualified independent invariant paths disagree")
    if np.sign(resolved) != np.sign(legacy):
        errors.append("qualified continuum and legacy grid current signs disagree")
    return AnchorCurrentInvariant(
        method_a="qualified_polar_area_gauss_richardson",
        method_b="qualified_vertical_polygon_gauss_richardson",
        ray_counts_a=ray_counts,
        ray_counts_b=ray_counts,
        values_a_hat=readonly(values_a),
        values_b_hat=readonly(values_b),
        final_value_a_hat=extrapolated_a,
        final_value_b_hat=extrapolated_b,
        resolved_value_hat=resolved,
        final_refinement_relative_change_a=change_a,
        final_refinement_relative_change_b=change_b,
        method_relative_difference=difference,
        legacy_grid_value_hat=legacy,
        legacy_relative_difference=_relative(legacy, resolved),
        maximum_relative_tolerance=maximum_relative_tolerance,
        success=not errors,
        status="success" if not errors else "failed_validation",
        errors=tuple(errors),
    )
