from __future__ import annotations

import numpy as np

from solver.free_boundary.elliptic import (
    DeltaStarOperator,
    independent_fourth_order_residual,
    manufactured_solution,
    run_manufactured_convergence,
)


def test_manufactured_non_square_sparse_solve_and_residual():
    R = np.linspace(0.71, 1.29, 51)
    Z = np.linspace(-0.41, 0.37, 59)
    RR, ZZ = np.meshgrid(R, Z, indexing="xy")
    exact, source = manufactured_solution(RR, ZZ)
    operator = DeltaStarOperator(R, Z)
    solved, diagnostic = operator.solve(source, exact)
    assert solved.shape == (59, 51)
    assert diagnostic.success
    assert diagnostic.relative_residual < 1.0e-11
    assert np.max(np.abs(solved - exact)) < 2.0e-4
    assert independent_fourth_order_residual(R, Z, exact, source) < 2.0e-8


def test_manufactured_solution_achieves_second_order_under_refinement():
    result = run_manufactured_convergence()
    assert result.success, result.errors
    assert min(result.maximum_error_orders) >= 1.8
    assert min(result.rms_error_orders) >= 1.8
    assert all(row.NR != row.NZ for row in result.rows)
    assert result.rows[-1].maximum_error_hat < result.rows[0].maximum_error_hat / 10.0


def test_delta_star_rejects_axis_and_nonuniform_grid():
    try:
        DeltaStarOperator(np.linspace(0.0, 1.0, 9), np.linspace(-1.0, 1.0, 11))
    except ValueError as error:
        assert "R>0" in str(error)
    else:
        raise AssertionError("R=0 grid was accepted")
    R = np.linspace(0.7, 1.3, 9)
    R[3] += 1.0e-3
    try:
        DeltaStarOperator(R, np.linspace(-1.0, 1.0, 11))
    except ValueError as error:
        assert "uniform R" in str(error)
    else:
        raise AssertionError("nonuniform R grid was accepted")
