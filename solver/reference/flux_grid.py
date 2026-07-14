"""Explicit non-square-safe normalized R-Z grids."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from solver.reference.coefficient_solver import CoefficientProblem, CoefficientSolution
from solver.reference.solovev_basis import flux


@dataclass(frozen=True)
class GridSpec:
    R_min_hat: float
    R_max_hat: float
    Z_min_hat: float
    Z_max_hat: float
    NR: int
    NZ: int

    def __post_init__(self) -> None:
        values = (self.R_min_hat, self.R_max_hat, self.Z_min_hat, self.Z_max_hat)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("grid bounds must be finite")
        if self.R_min_hat <= 0.0 or self.R_max_hat <= self.R_min_hat:
            raise ValueError("grid requires 0 < R_min_hat < R_max_hat")
        if self.Z_max_hat <= self.Z_min_hat:
            raise ValueError("grid requires Z_min_hat < Z_max_hat")
        if self.NR < 3 or self.NZ < 3:
            raise ValueError("grid requires NR,NZ >= 3")

    @property
    def R_hat(self) -> NDArray[np.float64]:
        return np.linspace(self.R_min_hat, self.R_max_hat, self.NR, dtype=np.float64)

    @property
    def Z_hat(self) -> NDArray[np.float64]:
        return np.linspace(self.Z_min_hat, self.Z_max_hat, self.NZ, dtype=np.float64)

    @property
    def dR_hat(self) -> float:
        return (self.R_max_hat - self.R_min_hat) / (self.NR - 1)

    @property
    def dZ_hat(self) -> float:
        return (self.Z_max_hat - self.Z_min_hat) / (self.NZ - 1)


@dataclass(frozen=True)
class AnalyticFluxGrid:
    spec: GridSpec
    R_hat: NDArray[np.float64]
    Z_hat: NDArray[np.float64]
    psi_hat: NDArray[np.float64]

    def __post_init__(self) -> None:
        if self.R_hat.shape != (self.spec.NR,):
            raise ValueError("R vector shape does not match GridSpec")
        if self.Z_hat.shape != (self.spec.NZ,):
            raise ValueError("Z vector shape does not match GridSpec")
        if self.psi_hat.shape != (self.spec.NZ, self.spec.NR):
            raise ValueError("flux array must have shape (NZ, NR)")
        if not np.all(np.isfinite(self.psi_hat)):
            raise ValueError("flux grid contains nonfinite values")


def evaluate_analytic_flux_grid(
    problem: CoefficientProblem, solution: CoefficientSolution, spec: GridSpec
) -> AnalyticFluxGrid:
    R_hat = spec.R_hat
    Z_hat = spec.Z_hat
    RR, ZZ = np.meshgrid(R_hat, Z_hat, indexing="xy")
    psi_hat = flux(
        RR,
        ZZ,
        problem.a_hat,
        problem.b_hat,
        solution.coefficients_hat,
        problem.basis_indices,
    )
    return AnalyticFluxGrid(spec, R_hat, Z_hat, np.asarray(psi_hat, dtype=np.float64))

