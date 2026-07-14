from __future__ import annotations

import numpy as np
import pytest
import sympy as sp

from solver.reference import solovev_basis as numeric
from solver.reference import symbolic_model as symbolic


def test_symbolic_grad_shafranov_equations_are_exact() -> None:
    assert sp.simplify(symbolic.operator(symbolic.PARTICULAR) - (symbolic.a * symbolic.R**2 + symbolic.b)) == 0
    for index, expression in symbolic.BASIS.items():
        assert symbolic.operator(expression) == 0, index


def test_stale_triangularity_leading_term_is_not_homogeneous() -> None:
    stale = symbolic.BASIS[8] - 2 * symbolic.Z**4 + 2 * symbolic.Z**2
    assert sp.simplify(symbolic.operator(stale)) != 0


@pytest.mark.parametrize("index", range(1, 10))
@pytest.mark.parametrize(
    ("operator", "numeric_function"),
    [
        ("value", numeric.basis_value),
        ("dR", numeric.basis_dR),
        ("dZ", numeric.basis_dZ),
        ("dRR", numeric.basis_dRR),
        ("dRZ", numeric.basis_dRZ),
        ("dZZ", numeric.basis_dZZ),
    ],
)
def test_independent_numpy_basis_matches_sympy(index: int, operator: str, numeric_function) -> None:
    R = np.array([0.73, 0.95, 1.0, 1.17, 1.42])
    Z = np.array([-0.23, 0.07, 0.0, -0.11, 0.31])
    expression = symbolic.expression_for_operator(symbolic.BASIS[index], operator)
    expected = np.asarray(sp.lambdify((symbolic.R, symbolic.Z), expression, "numpy")(R, Z), dtype=float)
    expected = np.broadcast_to(expected, R.shape)
    actual = numeric_function(index, R, Z)
    np.testing.assert_allclose(actual, expected, rtol=2e-12, atol=2e-13)


@pytest.mark.parametrize(
    ("operator", "numeric_function"),
    [
        ("value", numeric.particular_value),
        ("dR", numeric.particular_dR),
        ("dZ", numeric.particular_dZ),
        ("dRR", numeric.particular_dRR),
        ("dRZ", numeric.particular_dRZ),
        ("dZZ", numeric.particular_dZZ),
    ],
)
def test_independent_numpy_particular_matches_sympy(operator: str, numeric_function) -> None:
    R = np.array([0.71, 0.93, 1.0, 1.21])
    Z = np.array([0.2, -0.1, 0.0, 0.3])
    a_hat, b_hat = 1.2, -1.0
    expression = symbolic.expression_for_operator(symbolic.PARTICULAR, operator)
    expected = np.asarray(
        sp.lambdify((symbolic.R, symbolic.Z, symbolic.a, symbolic.b), expression, "numpy")(
            R, Z, a_hat, b_hat
        ),
        dtype=float,
    )
    expected = np.broadcast_to(expected, R.shape)
    actual = numeric_function(R, Z, a_hat, b_hat)
    np.testing.assert_allclose(actual, expected, rtol=2e-12, atol=2e-13)


def test_basis_values_at_axis_are_known() -> None:
    expected = [1.0, 1.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    actual = [float(numeric.basis_value(index, 1.0, 0.0)) for index in range(1, 10)]
    np.testing.assert_allclose(actual, expected, rtol=0.0, atol=0.0)
    assert float(numeric.particular_value(1.0, 0.0, 1.2, -1.0)) == pytest.approx(0.4)


def test_numeric_grad_shafranov_operator_has_expected_source() -> None:
    rng = np.random.default_rng(202207)
    R = rng.uniform(0.6, 1.5, 100)
    Z = rng.uniform(-0.5, 0.5, 100)
    coefficients = rng.normal(size=9)
    actual = numeric.grad_shafranov_operator(R, Z, 1.2, -1.0, coefficients, range(1, 10))
    np.testing.assert_allclose(actual, 1.2 * R**2 - 1.0, rtol=3e-12, atol=3e-12)


def test_even_and_odd_parity() -> None:
    R = np.array([0.8, 1.0, 1.2])
    Z = np.array([0.07, 0.13, 0.21])
    for index in (1, 2, 3, 4, 8, 9):
        np.testing.assert_allclose(numeric.basis_value(index, R, Z), numeric.basis_value(index, R, -Z))
    for index in (5, 6, 7):
        np.testing.assert_allclose(numeric.basis_value(index, R, Z), -numeric.basis_value(index, R, -Z))


def test_current_density_matches_source_sign() -> None:
    R = np.array([0.8, 1.0, 1.2])
    j_phi = numeric.current_density_hat(R, 0.0, 1.2, -1.0)
    np.testing.assert_allclose(-R * j_phi, 1.2 * R**2 - 1.0)


@pytest.mark.parametrize("bad_R", [0.0, -1.0, np.nan, np.inf])
def test_invalid_radius_is_rejected(bad_R: float) -> None:
    with pytest.raises(ValueError):
        numeric.basis_value(1, bad_R, 0.0)

