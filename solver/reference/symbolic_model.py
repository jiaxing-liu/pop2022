"""SymPy authority implementation of the frozen Solov'ev expressions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import sympy as sp


R, Z, a, b = sp.symbols("R Z a b", real=True)

PARTICULAR = a * R**4 / 8 + b * (R**2 * sp.log(R) - R**2 / 2) / 2
BASIS: dict[int, sp.Expr] = {
    1: sp.Integer(1),
    2: R**2,
    3: Z**2 - R**2 * sp.log(R),
    4: R**4 - 4 * R**2 * Z**2,
    5: Z,
    6: R**2 * Z,
    7: Z**3 - 3 * R**2 * Z * sp.log(R),
    8: 2 * Z**4 - 9 * R**2 * Z**2 - 12 * R**2 * Z**2 * sp.log(R) + 3 * R**4 * sp.log(R),
    9: R**6 - 12 * R**4 * Z**2 + 8 * R**2 * Z**4,
}


def operator(expression: sp.Expr) -> sp.Expr:
    """Return the exact Grad-Shafranov operator applied to ``expression``."""

    return sp.simplify(sp.diff(expression, R, 2) - sp.diff(expression, R) / R + sp.diff(expression, Z, 2))


def expression_for_operator(expression: sp.Expr, derivative_operator: str) -> sp.Expr:
    operations = {
        "value": expression,
        "dR": sp.diff(expression, R),
        "dZ": sp.diff(expression, Z),
        "dRR": sp.diff(expression, R, 2),
        "dRZ": sp.diff(expression, R, Z),
        "dZZ": sp.diff(expression, Z, 2),
    }
    try:
        return operations[derivative_operator]
    except KeyError as exc:
        raise ValueError(f"unsupported derivative operator {derivative_operator!r}") from exc


def flux_expression(
    coefficients: Sequence[sp.Expr], basis_indices: Sequence[int]
) -> sp.Expr:
    if len(coefficients) != len(basis_indices):
        raise ValueError("coefficient and basis-index lengths differ")
    try:
        homogeneous = sum(
            (coefficient * BASIS[index] for coefficient, index in zip(coefficients, basis_indices, strict=True)),
            sp.Integer(0),
        )
    except KeyError as exc:
        raise ValueError(f"unsupported paper basis index {exc.args[0]!r}") from exc
    return PARTICULAR + homogeneous


def decimal(value: float | int | str, digits: int = 80) -> sp.Float:
    """Create a high-precision decimal without first rounding through binary."""

    return sp.Float(str(value), digits)


def evaluate(
    expression: sp.Expr,
    substitutions: Mapping[sp.Symbol, float | int | str | sp.Expr],
    digits: int = 80,
) -> sp.Expr:
    high_precision = {
        symbol: value if isinstance(value, sp.Expr) else decimal(value, digits)
        for symbol, value in substitutions.items()
    }
    return sp.N(expression.subs(high_precision), digits)

