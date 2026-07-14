"""Constraint construction and dual coefficient solvers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import sympy as sp
from numpy.typing import NDArray

from solver.reference import solovev_basis as numeric
from solver.reference import symbolic_model as symbolic


Operator = Literal["value", "dR", "dZ", "dRR", "dRZ", "dZZ"]


@dataclass(frozen=True)
class ConstraintTerm:
    operator: Operator
    R_hat: float
    Z_hat: float
    multiplier: float = 1.0


@dataclass(frozen=True)
class LinearConstraint:
    label: str
    terms: tuple[ConstraintTerm, ...]
    target_hat: float = 0.0


@dataclass(frozen=True)
class CoefficientProblem:
    family: str
    a_hat: float
    b_hat: float
    basis_indices: tuple[int, ...]
    constraints: tuple[LinearConstraint, ...]
    magnetic_axis: tuple[float, float]
    x_points: tuple[tuple[float, float], ...]
    limiting_x_point_index: int = 0
    flux_gauge: str = "axis_zero"

    def __post_init__(self) -> None:
        if len(self.constraints) < len(self.basis_indices):
            raise ValueError("coefficient problem is underdetermined")
        if len(set(self.basis_indices)) != len(self.basis_indices):
            raise ValueError("basis indices must be unique")
        if not (0 <= self.limiting_x_point_index < len(self.x_points)):
            raise ValueError("limiting X-point index is invalid")


@dataclass(frozen=True)
class CoefficientSolution:
    method: str
    coefficients_hat: NDArray[np.float64]
    matrix: NDArray[np.float64]
    rhs: NDArray[np.float64]
    residual: NDArray[np.float64]
    residual_norm: float
    relative_residual: float
    max_abs_residual: float
    matrix_rank: int
    condition_number: float
    singular_values: NDArray[np.float64]
    rank_tolerance: float
    success: bool
    status: str
    warnings: tuple[str, ...]
    coefficient_decimal_strings: tuple[str, ...] = ()


def _single(operator: Operator, R_hat: float, Z_hat: float, label: str) -> LinearConstraint:
    return LinearConstraint(label, (ConstraintTerm(operator, R_hat, Z_hat),))


def symmetric_problem(
    *,
    a_hat: float = 1.2,
    b_hat: float = -1.0,
    magnetic_axis: tuple[float, float] = (1.0, 0.0),
    x_point: tuple[float, float] = (0.95, 0.06),
) -> CoefficientProblem:
    Ra, Za = magnetic_axis
    Rx, Zx = x_point
    return CoefficientProblem(
        family="up_down_symmetric_4term",
        a_hat=a_hat,
        b_hat=b_hat,
        basis_indices=(1, 2, 3, 4),
        constraints=(
            _single("dR", Rx, Zx, "dpsi_dR_at_upper_x"),
            _single("dZ", Rx, Zx, "dpsi_dZ_at_upper_x"),
            _single("value", Ra, Za, "psi_axis_gauge_zero"),
            _single("dR", Ra, Za, "dpsi_dR_at_axis"),
        ),
        magnetic_axis=magnetic_axis,
        x_points=(x_point, (Rx, -Zx)),
    )


def asymmetric_problem(
    *,
    a_hat: float = 1.2,
    b_hat: float = -1.0,
    magnetic_axis: tuple[float, float] = (1.0, 0.0),
    lower_x_point: tuple[float, float] = (0.95, -0.06),
    upper_x_point: tuple[float, float] = (0.94, 0.07),
) -> CoefficientProblem:
    Ra, Za = magnetic_axis
    Rl, Zl = lower_x_point
    Ru, Zu = upper_x_point
    return CoefficientProblem(
        family="up_down_asymmetric_7term",
        a_hat=a_hat,
        b_hat=b_hat,
        basis_indices=(1, 2, 3, 4, 5, 6, 7),
        constraints=(
            _single("dR", Rl, Zl, "dpsi_dR_at_lower_x"),
            _single("dZ", Rl, Zl, "dpsi_dZ_at_lower_x"),
            _single("value", Ra, Za, "psi_axis_gauge_zero"),
            _single("dR", Ra, Za, "dpsi_dR_at_axis"),
            _single("dZ", Ra, Za, "dpsi_dZ_at_axis"),
            _single("dR", Ru, Zu, "dpsi_dR_at_upper_x"),
            _single("dZ", Ru, Zu, "dpsi_dZ_at_upper_x"),
        ),
        magnetic_axis=magnetic_axis,
        x_points=(lower_x_point, upper_x_point),
        limiting_x_point_index=0,
    )


def triangularity_problem(
    *,
    a_hat: float = 1.2,
    b_hat: float = -1.0,
    magnetic_axis: tuple[float, float] = (1.0, 0.0),
    x_point: tuple[float, float] = (0.98, 0.06),
    inner_midplane_R_hat: float = 0.95,
    outer_midplane_R_hat: float = 1.05,
) -> CoefficientProblem:
    Ra, Za = magnetic_axis
    Rx, Zx = x_point
    value_difference_outer = LinearConstraint(
        "psi_outer_equals_psi_x",
        (
            ConstraintTerm("value", outer_midplane_R_hat, 0.0, 1.0),
            ConstraintTerm("value", Rx, Zx, -1.0),
        ),
    )
    value_difference_inner = LinearConstraint(
        "psi_inner_equals_psi_x",
        (
            ConstraintTerm("value", inner_midplane_R_hat, 0.0, 1.0),
            ConstraintTerm("value", Rx, Zx, -1.0),
        ),
    )
    return CoefficientProblem(
        family="nonunit_triangularity_6term",
        a_hat=a_hat,
        b_hat=b_hat,
        basis_indices=(1, 2, 3, 4, 8, 9),
        constraints=(
            _single("dR", Rx, Zx, "dpsi_dR_at_upper_x"),
            _single("dZ", Rx, Zx, "dpsi_dZ_at_upper_x"),
            _single("dR", Ra, Za, "dpsi_dR_at_axis"),
            value_difference_outer,
            value_difference_inner,
            _single("value", Ra, Za, "psi_axis_gauge_zero"),
        ),
        magnetic_axis=magnetic_axis,
        x_points=(x_point, (Rx, -Zx)),
    )


NUMERIC_PARTICULAR = {
    "value": numeric.particular_value,
    "dR": numeric.particular_dR,
    "dZ": numeric.particular_dZ,
    "dRR": numeric.particular_dRR,
    "dRZ": numeric.particular_dRZ,
    "dZZ": numeric.particular_dZZ,
}
NUMERIC_BASIS = {
    "value": numeric.basis_value,
    "dR": numeric.basis_dR,
    "dZ": numeric.basis_dZ,
    "dRR": numeric.basis_dRR,
    "dRZ": numeric.basis_dRZ,
    "dZZ": numeric.basis_dZZ,
}


def build_system_numpy(problem: CoefficientProblem) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    matrix = np.empty((len(problem.constraints), len(problem.basis_indices)), dtype=np.float64)
    rhs = np.empty(len(problem.constraints), dtype=np.float64)
    for row, constraint in enumerate(problem.constraints):
        particular_value = 0.0
        for column, basis_index in enumerate(problem.basis_indices):
            matrix[row, column] = sum(
                term.multiplier
                * float(NUMERIC_BASIS[term.operator](basis_index, term.R_hat, term.Z_hat))
                for term in constraint.terms
            )
        for term in constraint.terms:
            particular_value += term.multiplier * float(
                NUMERIC_PARTICULAR[term.operator](
                    term.R_hat, term.Z_hat, problem.a_hat, problem.b_hat
                )
            )
        rhs[row] = constraint.target_hat - particular_value
    return matrix, rhs


def _diagnose_solution(
    *,
    method: str,
    coefficients: NDArray[np.float64],
    matrix: NDArray[np.float64],
    rhs: NDArray[np.float64],
    condition_warning: float,
    condition_failure: float,
    residual_failure: float,
    coefficient_decimal_strings: tuple[str, ...] = (),
) -> CoefficientSolution:
    singular_values = np.linalg.svd(matrix, compute_uv=False)
    rank_tolerance = max(matrix.shape) * np.finfo(np.float64).eps * singular_values[0]
    rank = int(np.count_nonzero(singular_values > rank_tolerance))
    condition = float(np.inf if singular_values[-1] == 0.0 else singular_values[0] / singular_values[-1])
    residual = matrix @ coefficients - rhs
    residual_norm = float(np.linalg.norm(residual))
    scale = max(float(np.linalg.norm(rhs)), np.finfo(np.float64).tiny)
    relative = residual_norm / scale
    maximum = float(np.max(np.abs(residual), initial=0.0))
    warnings: list[str] = []
    failures: list[str] = []
    if not np.all(np.isfinite(matrix)) or not np.all(np.isfinite(rhs)) or not np.all(np.isfinite(coefficients)):
        failures.append("nonfinite coefficient system or solution")
    if rank < len(coefficients):
        failures.append(f"rank deficient: rank {rank}, unknowns {len(coefficients)}")
    if condition >= condition_failure:
        failures.append(f"condition number {condition:.6g} exceeds failure threshold")
    elif condition >= condition_warning:
        warnings.append(f"condition number {condition:.6g} exceeds warning threshold")
    if relative > residual_failure:
        failures.append(f"relative residual {relative:.6g} exceeds failure threshold")
    success = not failures
    status = "success_with_warnings" if success and warnings else "success" if success else "failed_numerics"
    return CoefficientSolution(
        method=method,
        coefficients_hat=coefficients,
        matrix=matrix,
        rhs=rhs,
        residual=residual,
        residual_norm=residual_norm,
        relative_residual=relative,
        max_abs_residual=maximum,
        matrix_rank=rank,
        condition_number=condition,
        singular_values=singular_values,
        rank_tolerance=float(rank_tolerance),
        success=success,
        status=status,
        warnings=tuple(warnings + failures),
        coefficient_decimal_strings=coefficient_decimal_strings,
    )


def solve_coefficients_numpy(
    problem: CoefficientProblem,
    *,
    condition_warning: float = 1.0e9,
    condition_failure: float = 1.0e13,
    residual_failure: float = 1.0e-8,
) -> CoefficientSolution:
    matrix, rhs = build_system_numpy(problem)
    singular_values = np.linalg.svd(matrix, compute_uv=False)
    rank_tolerance = max(matrix.shape) * np.finfo(np.float64).eps * singular_values[0]
    rank = int(np.count_nonzero(singular_values > rank_tolerance))
    if matrix.shape[0] == matrix.shape[1] and rank == matrix.shape[1]:
        coefficients = np.linalg.solve(matrix, rhs)
        method = "numpy_solve_with_svd_diagnostics"
    else:
        coefficients, _, _, _ = np.linalg.lstsq(matrix, rhs, rcond=None)
        method = "numpy_svd_lstsq"
    return _diagnose_solution(
        method=method,
        coefficients=np.asarray(coefficients, dtype=np.float64),
        matrix=matrix,
        rhs=rhs,
        condition_warning=condition_warning,
        condition_failure=condition_failure,
        residual_failure=residual_failure,
    )


def build_system_sympy(
    problem: CoefficientProblem, *, digits: int = 80
) -> tuple[sp.Matrix, sp.Matrix]:
    rows: list[list[sp.Expr]] = []
    right: list[sp.Expr] = []
    substitutions_common = {
        symbolic.a: symbolic.decimal(problem.a_hat, digits),
        symbolic.b: symbolic.decimal(problem.b_hat, digits),
    }
    for constraint in problem.constraints:
        row: list[sp.Expr] = []
        for basis_index in problem.basis_indices:
            value = sp.Integer(0)
            for term in constraint.terms:
                expression = symbolic.expression_for_operator(
                    symbolic.BASIS[basis_index], term.operator
                )
                value += symbolic.decimal(term.multiplier, digits) * expression.subs(
                    {
                        symbolic.R: symbolic.decimal(term.R_hat, digits),
                        symbolic.Z: symbolic.decimal(term.Z_hat, digits),
                    }
                )
            row.append(sp.N(value, digits))
        particular = sp.Integer(0)
        for term in constraint.terms:
            expression = symbolic.expression_for_operator(symbolic.PARTICULAR, term.operator)
            particular += symbolic.decimal(term.multiplier, digits) * expression.subs(
                substitutions_common
                | {
                    symbolic.R: symbolic.decimal(term.R_hat, digits),
                    symbolic.Z: symbolic.decimal(term.Z_hat, digits),
                }
            )
        rows.append(row)
        right.append(sp.N(symbolic.decimal(constraint.target_hat, digits) - particular, digits))
    return sp.Matrix(rows), sp.Matrix(right)


def solve_coefficients_sympy(
    problem: CoefficientProblem,
    *,
    digits: int = 80,
    condition_warning: float = 1.0e9,
    condition_failure: float = 1.0e13,
    residual_failure: float = 1.0e-8,
) -> CoefficientSolution:
    matrix_symbolic, rhs_symbolic = build_system_sympy(problem, digits=digits)
    if matrix_symbolic.rows == matrix_symbolic.cols:
        coefficients_symbolic = matrix_symbolic.inv().multiply(rhs_symbolic)
    else:
        coefficients_symbolic = (matrix_symbolic.T * matrix_symbolic).inv() * matrix_symbolic.T * rhs_symbolic
    decimal_strings = tuple(str(sp.N(value, digits)) for value in coefficients_symbolic)
    coefficients = np.array([float(value) for value in coefficients_symbolic], dtype=np.float64)
    matrix = np.array(matrix_symbolic.tolist(), dtype=np.float64)
    rhs = np.array(rhs_symbolic, dtype=np.float64).reshape(-1)
    return _diagnose_solution(
        method=f"sympy_{digits}_digit_matrix_solve",
        coefficients=coefficients,
        matrix=matrix,
        rhs=rhs,
        condition_warning=condition_warning,
        condition_failure=condition_failure,
        residual_failure=residual_failure,
        coefficient_decimal_strings=decimal_strings,
    )
