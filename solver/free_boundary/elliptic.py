"""Sparse second-order cylindrical Delta-star Dirichlet solver."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import csc_matrix, lil_matrix
from scipy.sparse.linalg import SuperLU, splu

from solver.free_boundary.model import (
    LinearSolveDiagnostics,
    ManufacturedConvergence,
    ManufacturedConvergenceRow,
    readonly,
)


FloatArray = NDArray[np.float64]


class DeltaStarOperator:
    """Reusable full-grid Dirichlet matrix for `psi_RR-psi_R/R+psi_ZZ`."""

    def __init__(self, R_hat: ArrayLike, Z_hat: ArrayLike) -> None:
        self.R_hat = readonly(R_hat)
        self.Z_hat = readonly(Z_hat)
        if self.R_hat.ndim != 1 or self.Z_hat.ndim != 1:
            raise ValueError("R/Z coordinates must be one-dimensional")
        if len(self.R_hat) < 5 or len(self.Z_hat) < 5:
            raise ValueError("Delta-star grid requires at least five nodes per axis")
        if self.R_hat[0] <= 0.0 or np.any(np.diff(self.R_hat) <= 0.0) or np.any(
            np.diff(self.Z_hat) <= 0.0
        ):
            raise ValueError("Delta-star coordinates must increase with R>0")
        dR = np.diff(self.R_hat)
        dZ = np.diff(self.Z_hat)
        if not np.allclose(dR, dR[0], rtol=2.0e-13, atol=2.0e-15):
            raise ValueError("production Delta-star operator requires uniform R")
        if not np.allclose(dZ, dZ[0], rtol=2.0e-13, atol=2.0e-15):
            raise ValueError("production Delta-star operator requires uniform Z")
        self.dR_hat = float(dR[0])
        self.dZ_hat = float(dZ[0])
        self.NR = len(self.R_hat)
        self.NZ = len(self.Z_hat)
        self.shape = (self.NZ, self.NR)
        matrix, boundary = self._assemble()
        self.matrix: csc_matrix = matrix.tocsc()
        self.boundary_flat_indices = readonly(boundary, dtype=np.int64)
        interior = np.ones(self.shape, dtype=bool)
        interior[[0, -1], :] = False
        interior[:, [0, -1]] = False
        interior.setflags(write=False)
        self.interior_mask = interior
        try:
            self._factor: SuperLU = splu(self.matrix)
        except Exception as error:
            raise ValueError(f"linear_solve_failed:factorization:{error}") from error

    def _assemble(self):
        count = self.NR * self.NZ
        matrix = lil_matrix((count, count), dtype=np.float64)
        boundary: list[int] = []
        inverse_dR2 = 1.0 / self.dR_hat**2
        inverse_dZ2 = 1.0 / self.dZ_hat**2
        for iz in range(self.NZ):
            for ir in range(self.NR):
                row = iz * self.NR + ir
                if iz in (0, self.NZ - 1) or ir in (0, self.NR - 1):
                    matrix[row, row] = 1.0
                    boundary.append(row)
                    continue
                R = float(self.R_hat[ir])
                first = 1.0 / (2.0 * R * self.dR_hat)
                matrix[row, row] = -2.0 * inverse_dR2 - 2.0 * inverse_dZ2
                matrix[row, row + 1] = inverse_dR2 - first
                matrix[row, row - 1] = inverse_dR2 + first
                matrix[row, row + self.NR] = inverse_dZ2
                matrix[row, row - self.NR] = inverse_dZ2
        return matrix, np.asarray(boundary, dtype=np.int64)

    def solve(
        self,
        source_hat: ArrayLike,
        boundary_values_hat: ArrayLike,
        *,
        residual_failure: float = 1.0e-10,
    ) -> tuple[FloatArray, LinearSolveDiagnostics]:
        source = np.asarray(source_hat, dtype=np.float64)
        if source.shape != self.shape or not np.all(np.isfinite(source)):
            raise ValueError("source must be a finite (NZ,NR) array")
        boundary_values = np.asarray(boundary_values_hat, dtype=np.float64)
        if boundary_values.shape == self.shape:
            boundary_vector = boundary_values.ravel()[self.boundary_flat_indices]
        elif boundary_values.shape == (len(self.boundary_flat_indices),):
            boundary_vector = boundary_values
        else:
            raise ValueError("boundary values must be full-grid or boundary-vector shaped")
        if not np.all(np.isfinite(boundary_vector)):
            raise ValueError("boundary values must be finite")
        rhs = source.ravel().copy()
        rhs[self.boundary_flat_indices] = boundary_vector
        try:
            flat = self._factor.solve(rhs)
        except Exception as error:
            raise ValueError(f"linear_solve_failed:{error}") from error
        if not np.all(np.isfinite(flat)):
            raise ValueError("linear_solve_failed:nonfinite_solution")
        residual = self.matrix @ flat - rhs
        absolute = float(np.max(np.abs(residual)))
        scale = max(float(np.max(np.abs(rhs))), np.finfo(float).tiny)
        relative = absolute / scale
        success = bool(relative <= residual_failure)
        diagnostic = LinearSolveDiagnostics(
            absolute_residual=absolute,
            relative_residual=relative,
            source_scale=float(np.max(np.abs(source[self.interior_mask]))),
            solution_scale=float(np.max(np.abs(flat))),
            success=success,
            status="success" if success else "linear_solve_failed",
        )
        if not success:
            raise ValueError(
                f"linear_solve_failed:relative_residual={relative:.6g}"
            )
        return readonly(flat.reshape(self.shape)), diagnostic

    def apply_interior(self, values_hat: ArrayLike) -> FloatArray:
        values = np.asarray(values_hat, dtype=np.float64)
        if values.shape != self.shape:
            raise ValueError("Delta-star field shape mismatch")
        result = (self.matrix @ values.ravel()).reshape(self.shape)
        return readonly(result)


def independent_fourth_order_residual(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    values_hat: ArrayLike,
    source_hat: ArrayLike,
) -> float:
    """Maximum independent fourth-order residual on the two-node inner core."""

    R = np.asarray(R_hat, dtype=np.float64)
    Z = np.asarray(Z_hat, dtype=np.float64)
    values = np.asarray(values_hat, dtype=np.float64)
    source = np.asarray(source_hat, dtype=np.float64)
    if values.shape != (len(Z), len(R)) or source.shape != values.shape:
        raise ValueError("independent residual arrays are mis-shaped")
    dR = float(R[1] - R[0])
    dZ = float(Z[1] - Z[0])
    center = values[2:-2, 2:-2]
    dRR = (
        -values[2:-2, 4:]
        + 16.0 * values[2:-2, 3:-1]
        - 30.0 * center
        + 16.0 * values[2:-2, 1:-3]
        - values[2:-2, :-4]
    ) / (12.0 * dR**2)
    dR_first = (
        -values[2:-2, 4:]
        + 8.0 * values[2:-2, 3:-1]
        - 8.0 * values[2:-2, 1:-3]
        + values[2:-2, :-4]
    ) / (12.0 * dR)
    dZZ = (
        -values[4:, 2:-2]
        + 16.0 * values[3:-1, 2:-2]
        - 30.0 * center
        + 16.0 * values[1:-3, 2:-2]
        - values[:-4, 2:-2]
    ) / (12.0 * dZ**2)
    residual = dRR - dR_first / R[None, 2:-2] + dZZ - source[2:-2, 2:-2]
    return float(np.max(np.abs(residual)))


def manufactured_solution(R_hat: ArrayLike, Z_hat: ArrayLike) -> tuple[FloatArray, FloatArray]:
    """Polynomial/logarithmic manufactured field and exact Delta-star source."""

    R, Z = np.broadcast_arrays(
        np.asarray(R_hat, dtype=np.float64), np.asarray(Z_hat, dtype=np.float64)
    )
    values = R**4 + 0.37 * R**2 * np.log(R) + 0.6 * R**2 * Z**2 + 0.25 * Z**4
    # Delta*(R^4)=8R^2; Delta*(R^2 log R)=2; Delta*(R^2 Z^2)=2R^2;
    # Delta*(Z^4)=12Z^2.
    source = 8.0 * R**2 + 0.74 + 1.2 * R**2 + 3.0 * Z**2
    return readonly(values), readonly(source)


def run_manufactured_convergence(
    grid_sizes: tuple[tuple[int, int], ...] = ((25, 29), (49, 57), (97, 113)),
    *,
    minimum_order: float = 1.8,
) -> ManufacturedConvergence:
    rows: list[ManufacturedConvergenceRow] = []
    for NR, NZ in grid_sizes:
        R = np.linspace(0.73, 1.31, NR)
        Z = np.linspace(-0.42, 0.37, NZ)
        RR, ZZ = np.meshgrid(R, Z, indexing="xy")
        exact, source = manufactured_solution(RR, ZZ)
        operator = DeltaStarOperator(R, Z)
        solved, diagnostic = operator.solve(source, exact)
        difference = solved - exact
        independent = independent_fourth_order_residual(R, Z, solved, source)
        rows.append(
            ManufacturedConvergenceRow(
                NR=NR,
                NZ=NZ,
                maximum_error_hat=float(np.max(np.abs(difference))),
                rms_error_hat=float(np.sqrt(np.mean(difference[operator.interior_mask] ** 2))),
                linear_relative_residual=diagnostic.relative_residual,
                independent_residual_hat=independent,
            )
        )
    maximum_orders: list[float] = []
    rms_orders: list[float] = []
    for first, second in zip(rows[:-1], rows[1:], strict=True):
        refinement = (second.NR - 1) / (first.NR - 1)
        maximum_orders.append(
            float(np.log(first.maximum_error_hat / second.maximum_error_hat) / np.log(refinement))
        )
        rms_orders.append(
            float(np.log(first.rms_error_hat / second.rms_error_hat) / np.log(refinement))
        )
    errors: list[str] = []
    if min((*maximum_orders, *rms_orders)) < minimum_order:
        errors.append("manufactured convergence order is below the required threshold")
    if any(row.linear_relative_residual > 1.0e-10 for row in rows):
        errors.append("manufactured linear residual exceeds threshold")
    return ManufacturedConvergence(
        rows=tuple(rows),
        maximum_error_orders=tuple(maximum_orders),
        rms_error_orders=tuple(rms_orders),
        minimum_required_order=minimum_order,
        success=not errors,
        status="success" if not errors else "failed_validation",
        errors=tuple(errors),
    )
