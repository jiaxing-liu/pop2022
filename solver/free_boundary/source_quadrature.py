"""Smooth cut-cell area/moment quadrature for an axis-connected polygon."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.free_boundary.model import CutCellQuadrature, readonly
from solver.reference.contour_geometry import without_duplicate_endpoint


FloatArray = NDArray[np.float64]


def conservative_nodal_source(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    weighted_cell_current_hat: ArrayLike,
) -> FloatArray:
    """Project cell-integrated current to a nodal GS source conservatively.

    Each cell current is shared between its four vertices. Dividing the assembled
    current mass by the tensor trapezoid weight gives nodal ``J_phi``; the GS
    source is then ``-R*J_phi``. Its trapezoid integral therefore preserves the
    signed cell current to roundoff on any uniform rectangular grid.
    """

    R = np.asarray(R_hat, dtype=np.float64)
    Z = np.asarray(Z_hat, dtype=np.float64)
    weighted = np.asarray(weighted_cell_current_hat, dtype=np.float64)
    if R.ndim != 1 or Z.ndim != 1 or weighted.shape != (len(Z) - 1, len(R) - 1):
        raise ValueError("conservative source coordinates/current shape mismatch")
    if (
        R[0] <= 0.0
        or np.any(np.diff(R) <= 0.0)
        or np.any(np.diff(Z) <= 0.0)
        or not np.all(np.isfinite(weighted))
    ):
        raise ValueError("conservative source input is invalid")
    current_mass = np.zeros((len(Z), len(R)), dtype=np.float64)
    current_mass[:-1, :-1] += 0.25 * weighted
    current_mass[1:, :-1] += 0.25 * weighted
    current_mass[:-1, 1:] += 0.25 * weighted
    current_mass[1:, 1:] += 0.25 * weighted
    dR = np.diff(R)
    dZ = np.diff(Z)
    radial_weights = np.empty(len(R), dtype=np.float64)
    vertical_weights = np.empty(len(Z), dtype=np.float64)
    radial_weights[0] = 0.5 * dR[0]
    radial_weights[-1] = 0.5 * dR[-1]
    radial_weights[1:-1] = 0.5 * (dR[:-1] + dR[1:])
    vertical_weights[0] = 0.5 * dZ[0]
    vertical_weights[-1] = 0.5 * dZ[-1]
    vertical_weights[1:-1] = 0.5 * (dZ[:-1] + dZ[1:])
    nodal_area = np.outer(vertical_weights, radial_weights)
    current_density = current_mass / nodal_area
    source = -R[None, :] * current_density
    if not np.all(np.isfinite(source)):
        raise ValueError("nonfinite_state:conservative_nodal_source")
    return readonly(source)


def boundary_moment_current(
    boundary_points_hat: ArrayLike,
    a_hat: float,
    b_hat: float,
) -> float:
    """Independently integrate ``J=-aR-b/R`` by Green-theorem moments."""

    points = without_duplicate_endpoint(
        np.asarray(boundary_points_hat, dtype=np.float64)
    )
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 3:
        raise ValueError("boundary moment curve is invalid")
    if np.any(points[:, 0] <= 0.0) or not np.all(np.isfinite(points)):
        raise ValueError("boundary moment curve requires finite R>0")
    signed_twice_area = float(
        np.sum(
            points[:, 0] * np.roll(points[:, 1], -1)
            - np.roll(points[:, 0], -1) * points[:, 1]
        )
    )
    if signed_twice_area < 0.0:
        points = points[::-1]
    closed = np.vstack((points, points[0]))
    first_R = closed[:-1, 0]
    second_R = closed[1:, 0]
    delta_R = second_R - first_R
    delta_Z = closed[1:, 1] - closed[:-1, 1]
    R_moment = 0.5 * np.sum(
        delta_Z * (first_R**2 + first_R * delta_R + delta_R**2 / 3.0)
    )
    log_average = np.empty_like(first_R)
    nearly_vertical = np.abs(delta_R) <= 32.0 * np.finfo(float).eps * np.maximum(
        first_R, second_R
    )
    log_average[nearly_vertical] = np.log(first_R[nearly_vertical])
    moving = ~nearly_vertical
    primitive_second = second_R[moving] * np.log(second_R[moving]) - second_R[moving]
    primitive_first = first_R[moving] * np.log(first_R[moving]) - first_R[moving]
    log_average[moving] = (primitive_second - primitive_first) / delta_R[moving]
    inverse_R_moment = float(np.sum(delta_Z * log_average))
    value = float(-a_hat * R_moment - b_hat * inverse_R_moment)
    if not np.isfinite(value):
        raise ValueError("nonfinite_state:boundary_moment_current")
    return value


def build_cut_cell_quadrature(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    boundary_points_hat: ArrayLike,
    *,
    order: int = 4,
    enforce_up_down_symmetry: bool = False,
) -> CutCellQuadrature:
    R = np.asarray(R_hat, dtype=np.float64)
    Z = np.asarray(Z_hat, dtype=np.float64)
    points = np.asarray(boundary_points_hat, dtype=np.float64)
    if R.ndim != 1 or Z.ndim != 1 or len(R) < 2 or len(Z) < 2:
        raise ValueError("cut-cell coordinates must be one-dimensional node vectors")
    if R[0] <= 0.0 or np.any(np.diff(R) <= 0.0) or np.any(np.diff(Z) <= 0.0):
        raise ValueError("cut-cell coordinates must increase with R>0")
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 8:
        raise ValueError("cut-cell boundary must have shape (N>=8,2)")
    if order < 2:
        raise ValueError("cut-cell Gauss order must be at least two")
    vertices = without_duplicate_endpoint(points)
    closed = np.vstack([vertices, vertices[0]])
    edge_R1 = closed[:-1, 0]
    edge_R2 = closed[1:, 0]
    edge_Z1 = closed[:-1, 1]
    edge_Z2 = closed[1:, 1]
    nodes, weights = np.polynomial.legendre.leggauss(order)
    shape = (len(Z) - 1, len(R) - 1)
    area = np.zeros(shape, dtype=np.float64)
    moment_R = np.zeros(shape, dtype=np.float64)
    moment_inverse_R = np.zeros(shape, dtype=np.float64)
    for ir, (lower_R, upper_R) in enumerate(zip(R[:-1], R[1:], strict=True)):
        # Vertical polygon intersections are piecewise linear in R but change
        # formula at every polygon vertex.  Split there before applying Gauss
        # quadrature; otherwise a higher Gauss order can disagree with the
        # production order even though both appear well resolved.
        internal = vertices[
            (vertices[:, 0] > lower_R) & (vertices[:, 0] < upper_R), 0
        ]
        edges = np.unique(np.r_[lower_R, internal, upper_R])
        for segment_lower, segment_upper in zip(edges[:-1], edges[1:], strict=True):
            if segment_upper <= segment_lower:
                continue
            sample_R = 0.5 * (segment_lower + segment_upper) + 0.5 * (
                segment_upper - segment_lower
            ) * nodes
            sample_weights = 0.5 * (segment_upper - segment_lower) * weights
            midpoint = 0.5 * (segment_lower + segment_upper)
            active = ((edge_R1 <= midpoint) & (midpoint < edge_R2)) | (
                (edge_R2 <= midpoint) & (midpoint < edge_R1)
            )
            if not np.any(active):
                continue
            active_R1 = edge_R1[active]
            active_R2 = edge_R2[active]
            active_Z1 = edge_Z1[active]
            active_Z2 = edge_Z2[active]
            slopes = (active_Z2 - active_Z1) / (active_R2 - active_R1)
            for value_R, weight_R in zip(sample_R, sample_weights, strict=True):
                intersections = np.sort(
                    active_Z1 + slopes * (value_R - active_R1)
                )
                if len(intersections) % 2:
                    raise ValueError(
                        "ambiguous_topology:odd_vertical_intersection_count"
                    )
                overlap = np.zeros(len(Z) - 1, dtype=np.float64)
                for lower, upper in zip(
                    intersections[0::2], intersections[1::2], strict=True
                ):
                    overlap += np.maximum(
                        0.0,
                        np.minimum(Z[1:], upper) - np.maximum(Z[:-1], lower),
                    )
                area[:, ir] += weight_R * overlap
                moment_R[:, ir] += weight_R * value_R * overlap
                moment_inverse_R[:, ir] += weight_R * overlap / value_R
    if enforce_up_down_symmetry:
        # The canonical double-null anchor has an exact Z-reflection symmetry.
        # Ray insertion at the two X points can otherwise introduce a tiny,
        # resolution-dependent odd component into the polygon quadrature.  This
        # projection is enabled only after the solver independently verifies
        # that the grid, frozen source and coil field have that symmetry.
        area = 0.5 * (area + area[::-1, :])
        moment_R = 0.5 * (moment_R + moment_R[::-1, :])
        moment_inverse_R = 0.5 * (
            moment_inverse_R + moment_inverse_R[::-1, :]
        )
    dR = np.diff(R)
    dZ = np.diff(Z)
    cell_area = np.outer(dZ, dR)
    fraction = area / cell_area
    if np.any(fraction > 1.0 + 5.0e-11):
        raise ValueError("cut-cell fraction exceeds one")
    fraction = np.clip(fraction, 0.0, 1.0)
    nodal = np.zeros((len(Z), len(R)), dtype=np.float64)
    nodal[:-1, :-1] += 0.25 * fraction
    nodal[1:, :-1] += 0.25 * fraction
    nodal[:-1, 1:] += 0.25 * fraction
    nodal[1:, 1:] += 0.25 * fraction
    return CutCellQuadrature(
        area_weights_hat2=readonly(area),
        R_moment_weights_hat3=readonly(moment_R),
        inverse_R_moment_weights_hat=readonly(moment_inverse_R),
        nodal_fraction=readonly(nodal),
        area_hat2=float(np.sum(area)),
        R_moment_hat3=float(np.sum(moment_R)),
        inverse_R_moment_hat=float(np.sum(moment_inverse_R)),
        order=order,
    )
