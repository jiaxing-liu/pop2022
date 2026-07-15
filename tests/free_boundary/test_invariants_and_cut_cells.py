from __future__ import annotations

import numpy as np
import pytest

from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.source_quadrature import build_cut_cell_quadrature
from solver.reference.contour_geometry import Curve


def test_two_independent_continuum_current_paths_converge(free_boundary_forward):
    invariant = compute_anchor_current(free_boundary_forward)
    assert invariant.success, invariant.errors
    assert invariant.resolved_value_hat < 0.0
    assert invariant.final_refinement_relative_change_a <= 1.0e-6
    assert invariant.final_refinement_relative_change_b <= 1.0e-6
    assert invariant.method_relative_difference <= 1.0e-6
    assert invariant.legacy_relative_difference > 1.0e-4
    assert abs(invariant.resolved_value_hat + 0.00139283923) < 2.0e-9


def test_cut_cell_quadrature_recovers_circle_area_and_moments():
    center_R = 1.05
    radius = 0.13
    theta = np.linspace(0.0, 2.0 * np.pi, 721, endpoint=False)
    points = np.column_stack(
        [center_R + radius * np.cos(theta), radius * np.sin(theta)]
    )
    R = np.linspace(0.82, 1.28, 93)
    Z = np.linspace(-0.23, 0.23, 97)
    quadrature = build_cut_cell_quadrature(R, Z, points, order=6)
    exact_area = np.pi * radius**2
    exact_R_moment = center_R * exact_area
    assert quadrature.area_hat2 == pytest.approx(exact_area, rel=2.0e-5)
    assert quadrature.R_moment_hat3 == pytest.approx(exact_R_moment, rel=2.0e-5)
    assert quadrature.inverse_R_moment_hat > 0.0
    dR = R[1] - R[0]
    dZ = Z[1] - Z[0]
    assert np.sum(quadrature.nodal_fraction) * dR * dZ == pytest.approx(
        quadrature.area_hat2, rel=2.0e-12
    )


def test_cut_cell_refinement_is_smooth_for_subcell_boundary_motion():
    R = np.linspace(0.8, 1.2, 81)
    Z = np.linspace(-0.2, 0.2, 83)
    theta = np.linspace(0.0, 2.0 * np.pi, 513, endpoint=False)
    first = np.column_stack([1.0 + 0.1 * np.cos(theta), 0.12 * np.sin(theta)])
    second = first.copy()
    second[:, 0] += 1.0e-5
    q1 = build_cut_cell_quadrature(R, Z, first)
    q2 = build_cut_cell_quadrature(R, Z, second)
    assert abs(q2.area_hat2 - q1.area_hat2) < 5.0e-7
    assert np.count_nonzero(q2.area_weights_hat2 - q1.area_weights_hat2) > 0


def test_polygon_vertex_splitting_makes_gauss_orders_independently_consistent():
    R = np.linspace(0.82, 1.18, 65)
    Z = np.linspace(-0.18, 0.18, 67)
    theta = np.linspace(0.0, 2.0 * np.pi, 257, endpoint=False)
    points = np.column_stack([1.0 + 0.085 * np.cos(theta), 0.11 * np.sin(theta)])
    production = build_cut_cell_quadrature(R, Z, points, order=4)
    refined = build_cut_cell_quadrature(R, Z, points, order=10)
    assert production.area_hat2 == pytest.approx(refined.area_hat2, rel=2.0e-13)
    assert production.R_moment_hat3 == pytest.approx(
        refined.R_moment_hat3, rel=2.0e-13
    )
    assert production.inverse_R_moment_hat == pytest.approx(
        refined.inverse_R_moment_hat, rel=2.0e-13
    )
