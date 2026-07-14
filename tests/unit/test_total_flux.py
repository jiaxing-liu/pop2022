from __future__ import annotations

import numpy as np

from solver.reference.coefficient_solver import solve_coefficients_numpy, symmetric_problem
from solver.reference.coil_response import independent_configuration
from solver.reference.contour_geometry import Curve
from solver.reference.flux_grid import GridSpec
from solver.reference.plasma_current import build_nested_midpoint_source
from solver.reference.total_flux import compute_flux_components, evaluate_surface_flux


def circle_curve(radius: float, level: float, count: int = 180) -> Curve:
    theta = np.linspace(0.0, 2.0 * np.pi, count, endpoint=False)
    return Curve(
        np.column_stack([1.0 + radius * np.cos(theta), radius * np.sin(theta)]),
        level,
        "manufactured_circle",
        True,
        "counter_clockwise",
    )


def test_surface_and_grid_flux_decompose_exactly_on_non_square_grid() -> None:
    problem = symmetric_problem()
    coefficients = solve_coefficients_numpy(problem)
    lcfs = circle_curve(0.08, 1.0)
    source = build_nested_midpoint_source(
        problem, lcfs, radial_count=24, vertical_count=20
    )
    filaments, groups = independent_configuration(
        np.array([[0.72, 0.35], [1.31, -0.28]])
    )
    currents = np.array([0.03, -0.02])
    surface = evaluate_surface_flux(
        "manufactured",
        circle_curve(0.09, 0.5, count=37),
        target_hat=0.5,
        flux_span_hat=0.2,
        source=source,
        filaments=filaments,
        groups=groups,
        currents_hat=currents,
        epsilon_hat2=1.0e-12,
        chunk_size=11,
    )
    np.testing.assert_array_equal(
        surface.psi_total_hat, surface.psi_plasma_hat + surface.psi_coils_hat
    )
    np.testing.assert_array_equal(surface.error_hat, surface.psi_total_hat - 0.5)
    components = compute_flux_components(
        problem,
        coefficients,
        source,
        filaments,
        groups,
        currents,
        lcfs,
        GridSpec(0.88, 1.12, -0.1, 0.1, 17, 13),
        epsilon_hat2=1.0e-12,
        chunk_size=7,
    )
    assert components.psi_total_hat.shape == (13, 17)
    np.testing.assert_array_equal(
        components.psi_total_hat,
        components.psi_plasma_hat + components.psi_coils_hat,
    )
    assert components.maximum_decomposition_error_hat == 0.0
    assert np.any(components.inside_lcfs)
