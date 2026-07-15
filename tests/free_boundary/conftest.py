from __future__ import annotations

import pytest

from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver, compare_anchor_bridge
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


@pytest.fixture(scope="session")
def free_boundary_forward():
    result = solve_forward_equilibrium(
        load_case("reference/inputs/symmetric_baseline.json")
    )
    assert result.success, result.errors
    return result


@pytest.fixture(scope="session")
def free_boundary_invariant(free_boundary_forward):
    result = compute_anchor_current(free_boundary_forward)
    assert result.success, result.errors
    return result


@pytest.fixture(scope="session")
def free_boundary_solver(free_boundary_forward, free_boundary_invariant):
    return FreeBoundarySolver(
        free_boundary_forward,
        free_boundary_invariant,
        axis_pressure_target_hat=0.00012338151786210893,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )


@pytest.fixture(scope="session")
def exact_free_boundary_anchor(free_boundary_solver):
    result = free_boundary_solver.solve_anchor()
    assert result.success, result.errors
    return result


@pytest.fixture(scope="session")
def exact_anchor_bridge(free_boundary_solver, exact_free_boundary_anchor):
    result = compare_anchor_bridge(free_boundary_solver, exact_free_boundary_anchor)
    assert result.success, result.errors
    return result
