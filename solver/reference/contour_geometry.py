"""Physical contour selection, canonicalization, and ray-root validation."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq, minimize_scalar
from scipy.spatial import cKDTree

# Matplotlib otherwise attempts to create a cache below a read-only home directory
# in managed compute environments. This cache is ephemeral and never source data.
os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "openfusionlab-matplotlib")
)
from matplotlib.figure import Figure  # noqa: E402


FloatArray = NDArray[np.float64]
FluxFunction = Callable[[FloatArray, FloatArray], FloatArray]


class ContourSelectionError(ValueError):
    """No unique physical contour satisfies the declared gates."""


@dataclass(frozen=True)
class Curve:
    points_hat: FloatArray
    level_hat: float
    method: str
    is_closed: bool
    orientation: str

    def __post_init__(self) -> None:
        points = np.asarray(self.points_hat, dtype=np.float64)
        if points.ndim != 2 or points.shape[1] != 2 or len(points) < 3:
            raise ValueError("curve points must have shape (N>=3, 2)")
        if not np.all(np.isfinite(points)) or not np.isfinite(self.level_hat):
            raise ValueError("curve contains nonfinite coordinates or level")


@dataclass(frozen=True)
class CandidateDiagnostics:
    index: int
    point_count: int
    closed_distance_hat: float
    is_closed: bool
    signed_area_hat2: float
    area_hat2: float
    perimeter_hat: float
    contains_axis: bool
    midplane_intersections_R_hat: tuple[float, ...]
    minimum_distance_to_x_hat: float | None
    maximum_flux_error_hat: float
    passed: bool
    rejection_reasons: tuple[str, ...]
    score: float


@dataclass(frozen=True)
class ContourSelection:
    raw_segments: tuple[FloatArray, ...]
    selected_index: int
    selected_curve: Curve
    candidates: tuple[CandidateDiagnostics, ...]


@dataclass(frozen=True)
class CurveComparison:
    area_a_hat2: float
    area_b_hat2: float
    relative_area_difference: float
    perimeter_a_hat: float
    perimeter_b_hat: float
    relative_perimeter_difference: float
    maximum_bidirectional_distance_hat: float
    rms_nearest_distance_hat: float


def remove_consecutive_duplicates(points: FloatArray, *, tolerance: float = 0.0) -> FloatArray:
    points = np.asarray(points, dtype=np.float64)
    if len(points) < 2:
        return points.copy()
    distances = np.linalg.norm(np.diff(points, axis=0), axis=1)
    keep = np.r_[True, distances > tolerance]
    return points[keep]


def without_duplicate_endpoint(points: FloatArray, *, tolerance: float = 1.0e-14) -> FloatArray:
    points = remove_consecutive_duplicates(points, tolerance=tolerance)
    if len(points) > 3 and np.linalg.norm(points[0] - points[-1]) <= tolerance:
        return points[:-1]
    return points


def signed_area(points: FloatArray) -> float:
    points = without_duplicate_endpoint(points)
    x = points[:, 0]
    y = points[:, 1]
    return float(0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def perimeter(points: FloatArray, *, closed: bool = True) -> float:
    points = without_duplicate_endpoint(points)
    differences = np.diff(points, axis=0)
    value = float(np.sum(np.linalg.norm(differences, axis=1)))
    if closed:
        value += float(np.linalg.norm(points[-1] - points[0]))
    return value


def point_in_polygon(point: tuple[float, float], polygon: FloatArray) -> bool:
    """Even-odd containment test, independent of Matplotlib's Path."""

    vertices = without_duplicate_endpoint(polygon)
    x, y = point
    inside = False
    x1, y1 = vertices[-1]
    for x2, y2 in vertices:
        if (y1 > y) != (y2 > y):
            crossing_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < crossing_x:
                inside = not inside
        x1, y1 = x2, y2
    return inside


def midplane_intersections(
    points: FloatArray, Z_mid_hat: float, *, tolerance: float = 1.0e-12
) -> tuple[float, ...]:
    vertices = without_duplicate_endpoint(points)
    closed = np.vstack([vertices, vertices[0]])
    intersections: list[float] = []
    for first, second in zip(closed[:-1], closed[1:], strict=True):
        z1 = first[1] - Z_mid_hat
        z2 = second[1] - Z_mid_hat
        if abs(z1) <= tolerance:
            intersections.append(float(first[0]))
        if z1 * z2 < 0.0:
            fraction = -z1 / (z2 - z1)
            intersections.append(float(first[0] + fraction * (second[0] - first[0])))
    intersections.sort()
    unique: list[float] = []
    for value in intersections:
        if not unique or abs(value - unique[-1]) > tolerance:
            unique.append(value)
    return tuple(unique)


def canonicalize_curve(
    points: FloatArray,
    *,
    level_hat: float,
    method: str,
    axis_Z_hat: float = 0.0,
) -> Curve:
    points = without_duplicate_endpoint(points)
    if signed_area(points) < 0.0:
        points = points[::-1].copy()
    maximum_R = float(np.max(points[:, 0]))
    radial_tolerance = max(np.finfo(float).eps * abs(maximum_R) * 32.0, 1.0e-14)
    candidates = np.flatnonzero(points[:, 0] >= maximum_R - radial_tolerance)
    start = int(candidates[np.argmin(np.abs(points[candidates, 1] - axis_Z_hat))])
    points = np.roll(points, -start, axis=0)
    return Curve(points, level_hat, method, True, "counter_clockwise")


def resample_closed_curve(curve: Curve, point_count: int) -> Curve:
    if point_count < 3:
        raise ValueError("closed curve resampling requires at least three points")
    points = without_duplicate_endpoint(curve.points_hat)
    closed = np.vstack([points, points[0]])
    segment_lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    keep_segments = segment_lengths > 0.0
    if np.count_nonzero(keep_segments) < 3:
        raise ValueError("curve has fewer than three nonzero segments")
    cumulative = np.r_[0.0, np.cumsum(segment_lengths)]
    total = cumulative[-1]
    samples = np.linspace(0.0, total, point_count, endpoint=False)
    R = np.interp(samples, cumulative, closed[:, 0])
    Z = np.interp(samples, cumulative, closed[:, 1])
    return Curve(
        np.column_stack([R, Z]),
        curve.level_hat,
        f"{curve.method}_arclength_{point_count}",
        True,
        curve.orientation,
    )


def extract_level_segments(
    R_hat: FloatArray,
    Z_hat: FloatArray,
    psi_hat: FloatArray,
    level_hat: float,
) -> tuple[FloatArray, ...]:
    R_hat = np.asarray(R_hat, dtype=np.float64)
    Z_hat = np.asarray(Z_hat, dtype=np.float64)
    psi_hat = np.asarray(psi_hat, dtype=np.float64)
    if R_hat.ndim != 1 or Z_hat.ndim != 1:
        raise ValueError("R_hat and Z_hat must be one-dimensional")
    if psi_hat.shape != (len(Z_hat), len(R_hat)):
        raise ValueError("psi_hat must have shape (NZ, NR)")
    if not np.all(np.isfinite(psi_hat)) or not np.isfinite(level_hat):
        raise ValueError("contour input must be finite")
    figure = Figure()
    axes = figure.subplots()
    contour_set = axes.contour(R_hat, Z_hat, psi_hat, levels=[level_hat])
    segments = tuple(
        remove_consecutive_duplicates(np.asarray(segment, dtype=np.float64))
        for segment in contour_set.allsegs[0]
        if len(segment) >= 3
    )
    figure.clear()
    return segments


def _candidate_diagnostics(
    index: int,
    points: FloatArray,
    *,
    axis: tuple[float, float],
    level_hat: float,
    flux_function: FluxFunction,
    closure_tolerance_hat: float,
    flux_tolerance_hat: float,
    midplane_tolerance_hat: float,
    expected_inner_R_hat: float | None,
    expected_outer_R_hat: float | None,
    limiting_x_point: tuple[float, float] | None,
    x_tolerance_hat: float | None,
) -> CandidateDiagnostics:
    closure_distance = float(np.linalg.norm(points[0] - points[-1]))
    is_closed = closure_distance <= closure_tolerance_hat
    area_signed = signed_area(points)
    area = abs(area_signed)
    curve_perimeter = perimeter(points, closed=is_closed)
    contains = is_closed and point_in_polygon(axis, points)
    intersections = midplane_intersections(points, axis[1]) if is_closed else ()
    values = np.asarray(flux_function(points[:, 0], points[:, 1]), dtype=np.float64)
    maximum_flux_error = float(np.max(np.abs(values - level_hat)))
    x_distance = None
    if limiting_x_point is not None:
        x_distance = float(
            np.min(np.linalg.norm(points - np.asarray(limiting_x_point), axis=1))
        )
    reasons: list[str] = []
    score = maximum_flux_error / max(flux_tolerance_hat, np.finfo(float).tiny)
    if not is_closed:
        reasons.append("not closed")
    if area <= closure_tolerance_hat**2:
        reasons.append("degenerate area")
    if not contains:
        reasons.append("does not contain magnetic axis")
    if maximum_flux_error > flux_tolerance_hat:
        reasons.append("direct flux error exceeds tolerance")
    if expected_inner_R_hat is not None:
        if not intersections:
            reasons.append("missing inner midplane intersection")
        else:
            error = abs(intersections[0] - expected_inner_R_hat)
            score += error / max(midplane_tolerance_hat, np.finfo(float).tiny)
            if error > midplane_tolerance_hat:
                reasons.append("inner midplane intersection mismatch")
    if expected_outer_R_hat is not None:
        if not intersections:
            reasons.append("missing outer midplane intersection")
        else:
            error = abs(intersections[-1] - expected_outer_R_hat)
            score += error / max(midplane_tolerance_hat, np.finfo(float).tiny)
            if error > midplane_tolerance_hat:
                reasons.append("outer midplane intersection mismatch")
    if x_distance is not None and x_tolerance_hat is not None:
        score += x_distance / max(x_tolerance_hat, np.finfo(float).tiny)
        if x_distance > x_tolerance_hat:
            reasons.append("limiting X-point distance exceeds tolerance")
    return CandidateDiagnostics(
        index=index,
        point_count=len(points),
        closed_distance_hat=closure_distance,
        is_closed=is_closed,
        signed_area_hat2=area_signed,
        area_hat2=area,
        perimeter_hat=curve_perimeter,
        contains_axis=contains,
        midplane_intersections_R_hat=intersections,
        minimum_distance_to_x_hat=x_distance,
        maximum_flux_error_hat=maximum_flux_error,
        passed=not reasons,
        rejection_reasons=tuple(reasons),
        score=float(score),
    )


def select_physical_contour(
    segments: tuple[FloatArray, ...],
    *,
    axis: tuple[float, float],
    level_hat: float,
    flux_function: FluxFunction,
    closure_tolerance_hat: float,
    flux_tolerance_hat: float,
    midplane_tolerance_hat: float,
    expected_inner_R_hat: float | None = None,
    expected_outer_R_hat: float | None = None,
    limiting_x_point: tuple[float, float] | None = None,
    x_tolerance_hat: float | None = None,
    ambiguity_score_tolerance: float = 0.05,
) -> ContourSelection:
    diagnostics = tuple(
        _candidate_diagnostics(
            index,
            segment,
            axis=axis,
            level_hat=level_hat,
            flux_function=flux_function,
            closure_tolerance_hat=closure_tolerance_hat,
            flux_tolerance_hat=flux_tolerance_hat,
            midplane_tolerance_hat=midplane_tolerance_hat,
            expected_inner_R_hat=expected_inner_R_hat,
            expected_outer_R_hat=expected_outer_R_hat,
            limiting_x_point=limiting_x_point,
            x_tolerance_hat=x_tolerance_hat,
        )
        for index, segment in enumerate(segments)
    )
    passing = sorted((item for item in diagnostics if item.passed), key=lambda item: item.score)
    if not passing:
        summary = "; ".join(
            f"segment {item.index}: {', '.join(item.rejection_reasons)}"
            for item in diagnostics
        )
        raise ContourSelectionError(f"no physical contour candidate passed: {summary}")
    if len(passing) > 1:
        margin = passing[1].score - passing[0].score
        scale = max(1.0, abs(passing[0].score))
        if margin <= ambiguity_score_tolerance * scale:
            raise ContourSelectionError(
                f"ambiguous physical contours {passing[0].index} and {passing[1].index}"
            )
    chosen = passing[0]
    canonical = canonicalize_curve(
        segments[chosen.index],
        level_hat=level_hat,
        method="matplotlib_contour",
        axis_Z_hat=axis[1],
    )
    return ContourSelection(segments, chosen.index, canonical, diagnostics)


def _ray_domain_limit(
    axis: tuple[float, float],
    direction: tuple[float, float],
    domain: tuple[float, float, float, float],
) -> float:
    R0, Z0 = axis
    dR, dZ = direction
    R_min, R_max, Z_min, Z_max = domain
    limits: list[float] = []
    if dR > 0.0:
        limits.append((R_max - R0) / dR)
    elif dR < 0.0:
        limits.append((R_min - R0) / dR)
    if dZ > 0.0:
        limits.append((Z_max - Z0) / dZ)
    elif dZ < 0.0:
        limits.append((Z_min - Z0) / dZ)
    positive = [value for value in limits if value > 0.0 and np.isfinite(value)]
    if not positive:
        raise ValueError("ray does not intersect a finite positive domain boundary")
    return min(positive) * (1.0 - 1.0e-12)


def trace_flux_surface_by_rays(
    flux_function: FluxFunction,
    *,
    axis: tuple[float, float],
    level_hat: float,
    domain: tuple[float, float, float, float],
    ray_count: int = 360,
    bracket_samples: int = 256,
    root_flux_tolerance_hat: float = 1.0e-11,
    required_points: tuple[tuple[float, float], ...] = (),
) -> Curve:
    if ray_count < 16 or bracket_samples < 16:
        raise ValueError("ray_count and bracket_samples must be at least 16")
    axis_value = float(
        np.asarray(flux_function(np.array(axis[0]), np.array(axis[1])))
    )
    if abs(axis_value - level_hat) <= root_flux_tolerance_hat:
        raise ValueError("requested level is indistinguishable from the axis flux")
    base_angles = np.linspace(0.0, 2.0 * np.pi, ray_count, endpoint=False)
    required_by_angle: dict[float, tuple[float, float]] = {}
    for point in required_points:
        radial = np.asarray(point, dtype=np.float64) - np.asarray(axis, dtype=np.float64)
        if not np.all(np.isfinite(radial)) or np.linalg.norm(radial) == 0.0:
            raise ValueError("required ray point must be finite and distinct from the axis")
        angle = float(np.mod(np.arctan2(radial[1], radial[0]), 2.0 * np.pi))
        value = float(np.asarray(flux_function(np.array(point[0]), np.array(point[1]))))
        if abs(value - level_hat) > root_flux_tolerance_hat:
            raise ValueError("required ray point is not on the requested flux level")
        required_by_angle[angle] = point
    angles = np.array(sorted(set(base_angles.tolist()) | set(required_by_angle)), dtype=np.float64)
    points = np.empty((len(angles), 2), dtype=np.float64)
    for index, theta in enumerate(angles):
        direction = (float(np.cos(theta)), float(np.sin(theta)))
        if theta in required_by_angle:
            points[index] = required_by_angle[theta]
            continue
        maximum_radius = _ray_domain_limit(axis, direction, domain)
        radii = np.linspace(0.0, maximum_radius, bracket_samples)
        R_values = axis[0] + radii * direction[0]
        Z_values = axis[1] + radii * direction[1]
        values = np.asarray(flux_function(R_values, Z_values), dtype=np.float64) - level_hat
        if not np.all(np.isfinite(values)):
            raise ValueError(f"nonfinite ray flux at angle index {index}")
        root: float | None = None
        exact = np.flatnonzero(np.abs(values) <= root_flux_tolerance_hat)
        exact = exact[exact > 0]
        if exact.size:
            root = float(radii[int(exact[0])])
        else:
            changes = np.flatnonzero(values[:-1] * values[1:] < 0.0)
            if changes.size:
                lower_index = int(changes[0])

                def scalar_value(radius: float) -> float:
                    return float(
                        np.asarray(
                            flux_function(
                                np.array(axis[0] + radius * direction[0]),
                                np.array(axis[1] + radius * direction[1]),
                            )
                        )
                    ) - level_hat

                root = float(
                    brentq(
                        scalar_value,
                        float(radii[lower_index]),
                        float(radii[lower_index + 1]),
                        xtol=1.0e-14,
                        rtol=4.0 * np.finfo(float).eps,
                    )
                )
            else:
                nearest = int(np.argmin(np.abs(values[1:]))) + 1
                lower = float(radii[max(0, nearest - 2)])
                upper = float(radii[min(len(radii) - 1, nearest + 2)])

                def scalar_absolute(radius: float) -> float:
                    value = np.asarray(
                        flux_function(
                            np.array(axis[0] + radius * direction[0]),
                            np.array(axis[1] + radius * direction[1]),
                        )
                    )
                    return abs(float(value) - level_hat)

                minimum = minimize_scalar(
                    scalar_absolute,
                    bounds=(lower, upper),
                    method="bounded",
                    options={"xatol": 1.0e-14},
                )
                if minimum.success and minimum.fun <= root_flux_tolerance_hat:
                    root = float(minimum.x)
        if root is None or root <= 0.0:
            raise ContourSelectionError(
                f"no first physical ray root at angle index {index}, theta={theta:.16g}"
            )
        points[index] = (
            axis[0] + root * direction[0],
            axis[1] + root * direction[1],
        )
    curve = canonicalize_curve(
        points,
        level_hat=level_hat,
        method=f"ray_root_{ray_count}_plus_{len(required_points)}_required",
        axis_Z_hat=axis[1],
    )
    residual = np.max(
        np.abs(
            np.asarray(flux_function(curve.points_hat[:, 0], curve.points_hat[:, 1]))
            - level_hat
        )
    )
    if residual > root_flux_tolerance_hat:
        raise ContourSelectionError(
            f"ray-root flux residual {residual:.6g} exceeds tolerance"
        )
    return curve


def compare_curves(curve_a: Curve, curve_b: Curve, *, sample_count: int = 720) -> CurveComparison:
    a = resample_closed_curve(curve_a, sample_count)
    b = resample_closed_curve(curve_b, sample_count)
    area_a = abs(signed_area(a.points_hat))
    area_b = abs(signed_area(b.points_hat))
    perimeter_a = perimeter(a.points_hat)
    perimeter_b = perimeter(b.points_hat)
    distances_ab = cKDTree(b.points_hat).query(a.points_hat)[0]
    distances_ba = cKDTree(a.points_hat).query(b.points_hat)[0]
    all_distances = np.r_[distances_ab, distances_ba]
    return CurveComparison(
        area_a_hat2=area_a,
        area_b_hat2=area_b,
        relative_area_difference=abs(area_a - area_b) / max(area_a, area_b),
        perimeter_a_hat=perimeter_a,
        perimeter_b_hat=perimeter_b,
        relative_perimeter_difference=abs(perimeter_a - perimeter_b)
        / max(perimeter_a, perimeter_b),
        maximum_bidirectional_distance_hat=float(np.max(all_distances)),
        rms_nearest_distance_hat=float(np.sqrt(np.mean(all_distances**2))),
    )
