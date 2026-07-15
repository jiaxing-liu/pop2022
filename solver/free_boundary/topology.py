"""Tracked stationary points and axis-connected separatrix for M5."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from solver.free_boundary.model import EquilibriumTopology, FreeBoundarySettings, readonly
from solver.reference.contour_geometry import (
    Curve,
    midplane_intersections,
    perimeter,
    point_in_polygon,
    signed_area,
    trace_flux_surface_by_rays,
)
from solver.response.model import PreviewBoundaryGeometry, PreviewSettings
from solver.response.preview import (
    _SplineField,
    _associate,
    _candidate_coordinates,
    _critical,
)


def domain_margin_cells(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    boundary_points_hat: ArrayLike,
) -> float:
    """Minimum boundary-to-box distance measured in the matching axis cells."""

    R = np.asarray(R_hat, dtype=np.float64)
    Z = np.asarray(Z_hat, dtype=np.float64)
    points = np.asarray(boundary_points_hat, dtype=np.float64)
    if (
        R.ndim != 1
        or Z.ndim != 1
        or points.ndim != 2
        or points.shape[1] != 2
        or len(R) < 2
        or len(Z) < 2
    ):
        raise ValueError("domain-margin inputs are invalid")
    dR = float(np.min(np.diff(R)))
    dZ = float(np.min(np.diff(Z)))
    return min(
        float(np.min(points[:, 0]) - R[0]) / dR,
        float(R[-1] - np.max(points[:, 0])) / dR,
        float(np.min(points[:, 1]) - Z[0]) / dZ,
        float(Z[-1] - np.max(points[:, 1])) / dZ,
    )


def _preview_settings(settings: FreeBoundarySettings) -> PreviewSettings:
    return PreviewSettings(
        ray_count=settings.ray_count,
        ray_bracket_samples=settings.ray_bracket_samples,
        root_flux_tolerance_hat=2.0e-10,
        critical_gradient_tolerance_hat=1.0e-9,
        critical_assignment_ambiguity_ratio=1.2,
        critical_maximum_seed_displacement_hat=0.04,
        hessian_condition_warning=1.0e7,
        hessian_condition_failure=1.0e11,
        minimum_domain_margin_cells=settings.minimum_lcfs_margin_cells,
    )


def _boundary_geometry(
    field: _SplineField,
    axis,
    x_points,
    all_candidates,
    limiting_index: int,
    settings: FreeBoundarySettings,
) -> PreviewBoundaryGeometry:
    limiting = x_points[limiting_index]
    span = limiting.psi_hat - axis.psi_hat
    if not np.isfinite(span) or span <= 0.0:
        raise ValueError("unsupported_flux_orientation")
    equality = max(1.0e-12, 1.0e-7 * span)
    for candidate in all_candidates:
        if candidate.classification != "saddle":
            continue
        candidate_span = candidate.psi_hat - axis.psi_hat
        if equality < candidate_span < span - equality:
            raise ValueError(
                "topology_changed:lower_competing_saddle:"
                f"R={candidate.R_hat:.17g}:Z={candidate.Z_hat:.17g}:"
                f"candidate_span={candidate_span:.17g}:"
                f"limiting_span={span:.17g}"
            )
    required = tuple(
        (point.R_hat, point.Z_hat)
        for point in x_points
        if abs(point.psi_hat - limiting.psi_hat) <= equality
    )
    try:
        raw_curve = trace_flux_surface_by_rays(
            field.value,
            axis=(axis.R_hat, axis.Z_hat),
            level_hat=limiting.psi_hat,
            domain=(
                float(field.R_hat[0]),
                float(field.R_hat[-1]),
                float(field.Z_hat[0]),
                float(field.Z_hat[-1]),
            ),
            ray_count=settings.ray_count,
            bracket_samples=settings.ray_bracket_samples,
            root_flux_tolerance_hat=min(2.0e-10, 1.0e-7 * span),
            required_points=required,
        )
    except Exception as error:
        raise ValueError(f"no_separatrix:{error}") from error
    curve = Curve(
        readonly(raw_curve.points_hat),
        raw_curve.level_hat,
        raw_curve.method,
        raw_curve.is_closed,
        raw_curve.orientation,
    )
    points = curve.points_hat
    if not point_in_polygon((axis.R_hat, axis.Z_hat), points):
        raise ValueError("no_closed_core")
    intersections = midplane_intersections(points, axis.Z_hat, tolerance=1.0e-10)
    if len(intersections) < 2:
        raise ValueError("no_closed_core:midplane")
    inner = float(intersections[0])
    outer = float(intersections[-1])
    top_point = tuple(map(float, points[int(np.argmax(points[:, 1]))]))
    bottom_point = tuple(map(float, points[int(np.argmin(points[:, 1]))]))
    # Required equal-flux X points are exact boundary vertices and may be the
    # vertical extrema. Prefer their exact refined coordinates when applicable.
    for point in x_points:
        if abs(point.psi_hat - limiting.psi_hat) > equality:
            continue
        if point.Z_hat >= top_point[1] - 1.0e-8:
            top_point = (point.R_hat, point.Z_hat)
        if point.Z_hat <= bottom_point[1] + 1.0e-8:
            bottom_point = (point.R_hat, point.Z_hat)
    minor = 0.5 * (outer - inner)
    if minor <= 0.0 or not top_point[1] > axis.Z_hat > bottom_point[1]:
        raise ValueError("no_closed_core:invalid_extrema")
    major = 0.5 * (outer + inner)
    values = np.asarray(field.value(points[:, 0], points[:, 1]), dtype=np.float64)
    maximum_flux_error = float(np.max(np.abs(values - limiting.psi_hat)))
    relative_flux_error = maximum_flux_error / span
    if relative_flux_error > settings.lcfs_relative_flux_failure:
        raise ValueError(
            f"no_separatrix:flux_error={relative_flux_error:.6g}"
        )
    margin = domain_margin_cells(field.R_hat, field.Z_hat, points)
    if margin < settings.minimum_lcfs_margin_cells:
        raise ValueError("domain_contact")
    return PreviewBoundaryGeometry(
        curve=curve,
        psi_axis_hat=axis.psi_hat,
        psi_boundary_hat=limiting.psi_hat,
        flux_span_hat=span,
        inner_midplane_R_hat=inner,
        outer_midplane_R_hat=outer,
        top_point_hat=top_point,
        bottom_point_hat=bottom_point,
        major_radius_hat=major,
        minor_radius_hat=minor,
        elongation=(top_point[1] - bottom_point[1]) / (2.0 * minor),
        upper_triangularity=(major - top_point[0]) / minor,
        lower_triangularity=(major - bottom_point[0]) / minor,
        area_hat2=abs(signed_area(points)),
        perimeter_hat=perimeter(points),
        maximum_flux_error_hat=maximum_flux_error,
        domain_margin_cells=margin,
    )


def find_equilibrium_topology(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    psi_total_hat: ArrayLike,
    *,
    axis_seed_hat: tuple[float, float],
    x_point_seeds_hat: tuple[tuple[float, float], ...],
    limiting_x_point_index: int,
    settings: FreeBoundarySettings,
    expected_axis_classification: str = "extremum",
) -> EquilibriumTopology:
    R = readonly(R_hat)
    Z = readonly(Z_hat)
    values = readonly(psi_total_hat)
    if values.shape != (len(Z), len(R)) or not np.all(np.isfinite(values)):
        raise ValueError("nonfinite_state:topology_field")
    if not x_point_seeds_hat or not 0 <= limiting_x_point_index < len(x_point_seeds_hat):
        raise ValueError("invalid_input:limiting_x_point_index")
    field = _SplineField(R, Z, values)
    preview_settings = _preview_settings(settings)
    coordinates = _candidate_coordinates(field, (axis_seed_hat, *x_point_seeds_hat))
    try:
        axis = _associate(
            field,
            coordinates,
            seed=axis_seed_hat,
            identifier="axis",
            expected=expected_axis_classification,
            settings=preview_settings,
        )
    except ValueError as error:
        message = str(error)
        if "ambiguous" in message:
            raise ValueError("multiple_axis_candidates") from error
        raise ValueError("no_magnetic_axis") from error
    try:
        x_points = tuple(
            _associate(
                field,
                coordinates,
                seed=seed,
                identifier=f"x{index}",
                expected="saddle",
                settings=preview_settings,
            )
            for index, seed in enumerate(x_point_seeds_hat)
        )
    except ValueError as error:
        message = str(error)
        if "ambiguous" in message:
            raise ValueError("multiple_x_candidates") from error
        raise ValueError("no_separatrix") from error
    assigned = {(round(axis.R_hat, 12), round(axis.Z_hat, 12))}
    assigned.update((round(point.R_hat, 12), round(point.Z_hat, 12)) for point in x_points)
    if len(assigned) != 1 + len(x_points):
        raise ValueError("ambiguous_topology:duplicate_stationary_branch")
    all_candidates = tuple(
        _critical(
            field,
            coordinate,
            identifier=f"candidate_{index}",
            seed=(float(coordinate[0]), float(coordinate[1])),
            assignment_margin_ratio=float("inf"),
        )
        for index, coordinate in enumerate(coordinates)
    )
    boundary = _boundary_geometry(
        field,
        axis,
        x_points,
        all_candidates,
        limiting_x_point_index,
        settings,
    )
    return EquilibriumTopology(
        axis=axis,
        x_points=x_points,
        all_candidates=all_candidates,
        limiting_x_point_index=limiting_x_point_index,
        boundary=boundary,
    )
