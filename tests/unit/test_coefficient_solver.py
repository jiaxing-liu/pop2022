from __future__ import annotations

import numpy as np
import pytest

from solver.reference.coefficient_solver import (
    asymmetric_problem,
    build_system_numpy,
    build_system_sympy,
    solve_coefficients_numpy,
    solve_coefficients_sympy,
    symmetric_problem,
    triangularity_problem,
)
from solver.reference.solovev_basis import derivative, flux


REFERENCE_CASES = [
    (
        symmetric_problem(x_point=(0.95, 0.06)),
        np.array([0.019709223637670623, -0.271002113528763, -0.5368326674931565, -0.14870711010890764]),
        0.0001028179315517852,
    ),
    (
        symmetric_problem(x_point=(0.95, 0.08)),
        np.array([-0.018131522088763535, -0.28016850535069426, -0.36713690094355733, -0.10169997256054222]),
        0.00013260096980750868,
    ),
    (
        asymmetric_problem(),
        np.array(
            [
                0.003573468452954459,
                -0.27185498567558064,
                -0.47058390246065673,
                -0.13171848277737383,
                -0.021558794216718625,
                0.021558794216712016,
                0.01798785500182487,
            ]
        ),
        0.00009154913521292052,
    ),
    (
        triangularity_problem(),
        np.array(
            [
                -6.119524431273406,
                -48.347920106906166,
                67.41154981193068,
                49.3805102439085,
                -20.71208557183913,
                4.686934294271061,
            ]
        ),
        0.00008772521209721162,
    ),
]


@pytest.mark.parametrize(("problem", "expected", "psi_x"), REFERENCE_CASES)
def test_numpy_and_sympy_solve_reference_coefficients(problem, expected, psi_x) -> None:
    numpy_solution = solve_coefficients_numpy(problem)
    sympy_solution = solve_coefficients_sympy(problem)
    assert numpy_solution.success
    assert sympy_solution.success
    assert numpy_solution.matrix_rank == len(problem.basis_indices)
    np.testing.assert_allclose(numpy_solution.matrix, sympy_solution.matrix, rtol=2e-14, atol=2e-14)
    np.testing.assert_allclose(numpy_solution.rhs, sympy_solution.rhs, rtol=2e-14, atol=2e-14)
    cross_tolerance = 6e-9 if problem.family == "nonunit_triangularity_6term" else 2e-11
    np.testing.assert_allclose(
        numpy_solution.coefficients_hat,
        sympy_solution.coefficients_hat,
        rtol=2e-11,
        atol=cross_tolerance,
    )
    # The triangularity source decimals come from an ill-conditioned machine solve.
    tolerance = 3e-8 if problem.family == "nonunit_triangularity_6term" else 3e-14
    np.testing.assert_allclose(numpy_solution.coefficients_hat, expected, rtol=0.0, atol=tolerance)
    limiting_x = problem.x_points[problem.limiting_x_point_index]
    actual_psi_x = float(
        flux(
            *limiting_x,
            problem.a_hat,
            problem.b_hat,
            numpy_solution.coefficients_hat,
            problem.basis_indices,
        )
    )
    assert actual_psi_x == pytest.approx(psi_x, abs=5e-12 if problem.family == "nonunit_triangularity_6term" else 2e-15)
    assert numpy_solution.max_abs_residual < 2e-13


@pytest.mark.parametrize("problem", [case[0] for case in REFERENCE_CASES])
def test_reference_constraints_are_satisfied_directly(problem) -> None:
    solution = solve_coefficients_numpy(problem)
    for constraint in problem.constraints:
        value = 0.0
        for term in constraint.terms:
            value += term.multiplier * float(
                derivative(
                    term.operator,
                    term.R_hat,
                    term.Z_hat,
                    problem.a_hat,
                    problem.b_hat,
                    solution.coefficients_hat,
                    problem.basis_indices,
                )
            )
        assert value == pytest.approx(constraint.target_hat, abs=2e-13)


def test_asymmetric_stationary_points_have_unequal_flux() -> None:
    problem = asymmetric_problem()
    solution = solve_coefficients_numpy(problem)
    values = [
        float(flux(R, Z, problem.a_hat, problem.b_hat, solution.coefficients_hat, problem.basis_indices))
        for R, Z in problem.x_points
    ]
    assert values[0] == pytest.approx(9.154913521292052e-5, abs=2e-15)
    assert values[1] == pytest.approx(1.562951154459591e-4, abs=2e-15)
    assert values[1] - values[0] == pytest.approx(6.474598023303857e-5, abs=3e-15)


def test_triangularity_uses_actual_x_point_not_stale_fortran_label() -> None:
    problem = triangularity_problem()
    solution = solve_coefficients_numpy(problem)
    gradient_actual = np.array(
        [
            derivative(op, 0.98, 0.06, problem.a_hat, problem.b_hat, solution.coefficients_hat, problem.basis_indices)
            for op in ("dR", "dZ")
        ],
        dtype=float,
    )
    gradient_stale = np.array(
        [
            derivative(op, 0.95, 0.06, problem.a_hat, problem.b_hat, solution.coefficients_hat, problem.basis_indices)
            for op in ("dR", "dZ")
        ],
        dtype=float,
    )
    assert np.linalg.norm(gradient_actual) < 2e-13
    assert np.linalg.norm(gradient_stale) > 1e-3


def test_reference_matrix_conditions_match_analysis() -> None:
    expected = [859.9969317538405, 553.1606395753041, 1014.0546685417796]
    problems = [
        symmetric_problem(x_point=(0.95, 0.06)),
        symmetric_problem(x_point=(0.95, 0.08)),
        asymmetric_problem(),
    ]
    for problem, condition in zip(problems, expected, strict=True):
        assert solve_coefficients_numpy(problem).condition_number == pytest.approx(condition, rel=2e-13)
    # The gauge-invariant axis-zero triangularity rows differ from the notebook's
    # boundary-zero rows but retain the documented severe sensitivity.
    assert solve_coefficients_numpy(triangularity_problem()).condition_number == pytest.approx(
        36470597.764660686, rel=2e-10
    )


def test_sympy_and_numpy_builders_are_independent_but_equal() -> None:
    problem = asymmetric_problem()
    numeric_matrix, numeric_rhs = build_system_numpy(problem)
    symbolic_matrix, symbolic_rhs = build_system_sympy(problem)
    np.testing.assert_allclose(numeric_matrix, np.asarray(symbolic_matrix, dtype=float), rtol=2e-14, atol=2e-14)
    np.testing.assert_allclose(numeric_rhs, np.asarray(symbolic_rhs, dtype=float).reshape(-1), rtol=2e-14, atol=2e-14)
