"""Plasma current masks, quadrature, and Green-function flux integration."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.reference.coefficient_solver import CoefficientProblem
from solver.reference.contour_geometry import Curve, without_duplicate_endpoint
from solver.reference.flux_grid import GridSpec
from solver.reference.green_function import ring_green_hat
from solver.reference.solovev_basis import current_density_hat


@dataclass(frozen=True)
class PlasmaSource:
    method: str
    R_hat: NDArray[np.float64]
    Z_hat: NDArray[np.float64]
    j_phi_hat: NDArray[np.float64]
    area_weights_hat2: NDArray[np.float64]
    weighted_current_hat: NDArray[np.float64]
    plasma_current_hat: float
    plasma_area_hat2: float
    nominal_shape: tuple[int, int]
    mask_point_count: int

    def __post_init__(self) -> None:
        shape = self.R_hat.shape
        if any(array.shape != shape for array in (self.Z_hat, self.j_phi_hat, self.area_weights_hat2, self.weighted_current_hat)):
            raise ValueError("plasma source arrays must share one shape")
        if not all(np.all(np.isfinite(array)) for array in (self.R_hat, self.Z_hat, self.j_phi_hat, self.area_weights_hat2, self.weighted_current_hat)):
            raise ValueError("plasma source contains nonfinite values")


def points_in_polygon(
    R_hat: ArrayLike, Z_hat: ArrayLike, polygon_hat: NDArray[np.float64]
) -> NDArray[np.bool_]:
    R, Z = np.broadcast_arrays(
        np.asarray(R_hat, dtype=np.float64), np.asarray(Z_hat, dtype=np.float64)
    )
    vertices = without_duplicate_endpoint(np.asarray(polygon_hat, dtype=np.float64))
    inside = np.zeros(R.shape, dtype=bool)
    x1, y1 = vertices[-1]
    for x2, y2 in vertices:
        crossing = (y1 > Z) != (y2 > Z)
        denominator = y2 - y1
        with np.errstate(divide="ignore", invalid="ignore"):
            crossing_R = (x2 - x1) * (Z - y1) / denominator + x1
        inside ^= crossing & (R < crossing_R)
        x1, y1 = x2, y2
    return inside


def trapezoid_weights(coordinates: NDArray[np.float64]) -> NDArray[np.float64]:
    coordinates = np.asarray(coordinates, dtype=np.float64)
    if coordinates.ndim != 1 or len(coordinates) < 2 or np.any(np.diff(coordinates) <= 0.0):
        raise ValueError("trapezoid coordinates must be a strictly increasing vector")
    weights = np.empty_like(coordinates)
    weights[0] = 0.5 * (coordinates[1] - coordinates[0])
    weights[-1] = 0.5 * (coordinates[-1] - coordinates[-2])
    if len(coordinates) > 2:
        weights[1:-1] = 0.5 * (coordinates[2:] - coordinates[:-2])
    return weights


def build_tensor_trapezoid_source(
    problem: CoefficientProblem, lcfs: Curve, grid: GridSpec
) -> PlasmaSource:
    R_vector = grid.R_hat
    Z_vector = grid.Z_hat
    RR, ZZ = np.meshgrid(R_vector, Z_vector, indexing="xy")
    mask = points_in_polygon(RR, ZZ, lcfs.points_hat)
    if not np.any(mask):
        raise ValueError("integration grid has no nodes inside LCFS")
    bounds = lcfs.points_hat
    tolerance = 2.0 * max(grid.dR_hat, grid.dZ_hat)
    if (
        np.min(bounds[:, 0]) < grid.R_min_hat - tolerance
        or np.max(bounds[:, 0]) > grid.R_max_hat + tolerance
        or np.min(bounds[:, 1]) < grid.Z_min_hat - tolerance
        or np.max(bounds[:, 1]) > grid.Z_max_hat + tolerance
    ):
        raise ValueError("integration grid does not cover LCFS")
    j_phi = current_density_hat(RR, ZZ, problem.a_hat, problem.b_hat)
    area_weights = np.outer(trapezoid_weights(Z_vector), trapezoid_weights(R_vector))
    source_R = RR[mask]
    source_Z = ZZ[mask]
    source_j = np.asarray(j_phi[mask], dtype=np.float64)
    source_weights = np.asarray(area_weights[mask], dtype=np.float64)
    weighted_current = source_j * source_weights
    return PlasmaSource(
        method="tensor_trapezoid_node_polygon",
        R_hat=source_R,
        Z_hat=source_Z,
        j_phi_hat=source_j,
        area_weights_hat2=source_weights,
        weighted_current_hat=weighted_current,
        plasma_current_hat=float(np.sum(weighted_current)),
        plasma_area_hat2=float(np.sum(source_weights)),
        nominal_shape=(grid.NZ, grid.NR),
        mask_point_count=int(np.count_nonzero(mask)),
    )


def vertical_intersections(points: NDArray[np.float64], R_hat: float) -> tuple[float, ...]:
    vertices = without_duplicate_endpoint(points)
    closed = np.vstack([vertices, vertices[0]])
    values: list[float] = []
    for first, second in zip(closed[:-1], closed[1:], strict=True):
        r1, r2 = first[0], second[0]
        if (r1 <= R_hat < r2) or (r2 <= R_hat < r1):
            fraction = (R_hat - r1) / (r2 - r1)
            values.append(float(first[1] + fraction * (second[1] - first[1])))
    values.sort()
    unique: list[float] = []
    for value in values:
        if not unique or abs(value - unique[-1]) > 1.0e-12:
            unique.append(value)
    return tuple(unique)


def build_nested_midpoint_source(
    problem: CoefficientProblem,
    boundary: Curve,
    *,
    radial_count: int,
    vertical_count: int | None = None,
    R_min_hat: float | None = None,
    R_max_hat: float | None = None,
) -> PlasmaSource:
    if radial_count < 2:
        raise ValueError("radial_count must be at least two")
    vertical_count = radial_count if vertical_count is None else vertical_count
    if vertical_count < 2:
        raise ValueError("vertical_count must be at least two")
    points = boundary.points_hat
    lower_R = float(np.min(points[:, 0])) if R_min_hat is None else R_min_hat
    upper_R = float(np.max(points[:, 0])) if R_max_hat is None else R_max_hat
    if not 0.0 < lower_R < upper_R:
        raise ValueError("invalid nested-midpoint radial bounds")
    dR = (upper_R - lower_R) / radial_count
    source_R: list[NDArray[np.float64]] = []
    source_Z: list[NDArray[np.float64]] = []
    source_weight: list[NDArray[np.float64]] = []
    skipped = 0
    for index in range(radial_count):
        R = lower_R + (index + 0.5) * dR
        intersections = vertical_intersections(points, R)
        if len(intersections) < 2:
            skipped += 1
            continue
        Z_min, Z_max = intersections[0], intersections[-1]
        dZ = (Z_max - Z_min) / vertical_count
        if dZ <= 0.0:
            skipped += 1
            continue
        Z = Z_min + (np.arange(vertical_count) + 0.5) * dZ
        source_R.append(np.full(vertical_count, R, dtype=np.float64))
        source_Z.append(Z)
        source_weight.append(np.full(vertical_count, dR * dZ, dtype=np.float64))
    if not source_R:
        raise ValueError("nested midpoint quadrature found no valid vertical slices")
    R_all = np.concatenate(source_R)
    Z_all = np.concatenate(source_Z)
    weights = np.concatenate(source_weight)
    j_phi = np.asarray(
        current_density_hat(R_all, Z_all, problem.a_hat, problem.b_hat), dtype=np.float64
    )
    weighted = j_phi * weights
    return PlasmaSource(
        method=f"nested_midpoint_{radial_count}x{vertical_count}_skipped_{skipped}",
        R_hat=R_all,
        Z_hat=Z_all,
        j_phi_hat=j_phi,
        area_weights_hat2=weights,
        weighted_current_hat=weighted,
        plasma_current_hat=float(np.sum(weighted)),
        plasma_area_hat2=float(np.sum(weights)),
        nominal_shape=(vertical_count, radial_count),
        mask_point_count=len(R_all),
    )


def plasma_flux_at_points(
    source: PlasmaSource,
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    *,
    epsilon_hat2: float = 1.0e-12,
    chunk_size: int = 128,
) -> NDArray[np.float64]:
    field_R, field_Z = np.broadcast_arrays(
        np.asarray(field_R_hat, dtype=np.float64),
        np.asarray(field_Z_hat, dtype=np.float64),
    )
    if not np.all(np.isfinite(field_R)) or not np.all(np.isfinite(field_Z)):
        raise ValueError("field coordinates must be finite")
    if np.any(field_R <= 0.0):
        raise ValueError("field radii must be positive")
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    flat_R = field_R.ravel()
    flat_Z = field_Z.ravel()
    result = np.empty_like(flat_R)
    for start in range(0, len(flat_R), chunk_size):
        stop = min(len(flat_R), start + chunk_size)
        response = ring_green_hat(
            flat_R[start:stop, None],
            flat_Z[start:stop, None],
            source.R_hat[None, :],
            source.Z_hat[None, :],
            epsilon_hat2=epsilon_hat2,
        )
        result[start:stop] = response @ source.weighted_current_hat
    if not np.all(np.isfinite(result)):
        raise FloatingPointError("plasma flux integration produced nonfinite values")
    return result.reshape(field_R.shape)
