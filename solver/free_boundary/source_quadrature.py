"""Smooth cut-cell area/moment quadrature for an axis-connected polygon."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from solver.free_boundary.model import CutCellQuadrature, readonly
from solver.reference.contour_geometry import without_duplicate_endpoint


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
