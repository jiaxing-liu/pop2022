"""Critical-point and scalar diagnostics for analytic equilibria."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from solver.reference.coefficient_solver import CoefficientProblem, CoefficientSolution
from solver.reference.solovev_basis import derivative


@dataclass(frozen=True)
class CriticalPointDiagnostics:
    R_hat: float
    Z_hat: float
    psi_hat: float
    gradient_hat: NDArray[np.float64]
    gradient_norm: float
    hessian_hat: NDArray[np.float64]
    hessian_eigenvalues: NDArray[np.float64]
    hessian_determinant: float
    classification: str
    stationary: bool


def classify_critical_point(
    problem: CoefficientProblem,
    solution: CoefficientSolution,
    R_hat: float,
    Z_hat: float,
    *,
    gradient_tolerance: float = 1.0e-9,
    hessian_tolerance: float = 1.0e-12,
) -> CriticalPointDiagnostics:
    values = {
        operator: float(
            derivative(
                operator,
                R_hat,
                Z_hat,
                problem.a_hat,
                problem.b_hat,
                solution.coefficients_hat,
                problem.basis_indices,
            )
        )
        for operator in ("value", "dR", "dZ", "dRR", "dRZ", "dZZ")
    }
    gradient = np.array([values["dR"], values["dZ"]], dtype=np.float64)
    hessian = np.array(
        [[values["dRR"], values["dRZ"]], [values["dRZ"], values["dZZ"]]],
        dtype=np.float64,
    )
    eigenvalues = np.linalg.eigvalsh(hessian)
    determinant = float(np.linalg.det(hessian))
    stationary = float(np.linalg.norm(gradient)) <= gradient_tolerance
    if determinant < -hessian_tolerance:
        classification = "saddle"
    elif determinant > hessian_tolerance and np.all(eigenvalues > 0.0):
        classification = "minimum"
    elif determinant > hessian_tolerance and np.all(eigenvalues < 0.0):
        classification = "maximum"
    else:
        classification = "degenerate"
    return CriticalPointDiagnostics(
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_hat=values["value"],
        gradient_hat=gradient,
        gradient_norm=float(np.linalg.norm(gradient)),
        hessian_hat=hessian,
        hessian_eigenvalues=eigenvalues,
        hessian_determinant=determinant,
        classification=classification,
        stationary=stationary,
    )

