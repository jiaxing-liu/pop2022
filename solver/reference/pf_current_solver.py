"""Diagnosed direct/least-squares PF-current matching."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True)
class PFCurrentSolution:
    method: str
    currents_hat: NDArray[np.float64]
    response_matrix: NDArray[np.float64]
    rhs_hat: NDArray[np.float64]
    residual_hat: NDArray[np.float64]
    residual_norm: float
    relative_residual: float
    maximum_matching_error: float
    rms_matching_error: float
    matrix_rank: int
    condition_number: float
    singular_values: NDArray[np.float64]
    rank_tolerance: float
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


def matching_rhs(psi_match_hat: float, psi_plasma_hat: ArrayLike) -> NDArray[np.float64]:
    plasma = np.asarray(psi_plasma_hat, dtype=np.float64)
    if not np.isfinite(psi_match_hat) or not np.all(np.isfinite(plasma)):
        raise ValueError("matching target and plasma flux must be finite")
    return np.full(plasma.shape, psi_match_hat, dtype=np.float64) - plasma


def solve_pf_currents(
    response_matrix: ArrayLike,
    rhs_hat: ArrayLike,
    *,
    flux_span_hat: float,
    condition_warning: float = 1.0e9,
    condition_failure: float = 1.0e13,
    relative_residual_failure: float = 1.0e-8,
) -> PFCurrentSolution:
    matrix = np.asarray(response_matrix, dtype=np.float64)
    rhs = np.asarray(rhs_hat, dtype=np.float64)
    if matrix.ndim != 2 or rhs.ndim != 1 or matrix.shape[0] != len(rhs):
        raise ValueError("response matrix/RHS shapes are inconsistent")
    rows, columns = matrix.shape
    if rows < columns:
        raise ValueError("PF matching system is underdetermined (M < N)")
    if columns == 0 or not np.isfinite(flux_span_hat) or flux_span_hat == 0.0:
        raise ValueError("PF matching requires unknowns and a nonzero finite flux span")
    errors: list[str] = []
    warnings: list[str] = []
    if not np.all(np.isfinite(matrix)) or not np.all(np.isfinite(rhs)):
        errors.append("response matrix or RHS contains NaN/Inf")
        singular_values = np.full(columns, np.nan)
        rank_tolerance = np.nan
        rank = 0
        condition = np.inf
        currents = np.full(columns, np.nan)
    else:
        singular_values = np.linalg.svd(matrix, compute_uv=False)
        rank_tolerance = max(matrix.shape) * np.finfo(float).eps * singular_values[0]
        rank = int(np.count_nonzero(singular_values > rank_tolerance))
        condition = float(
            np.inf if singular_values[-1] == 0.0 else singular_values[0] / singular_values[-1]
        )
        if rank < columns:
            errors.append(f"rank deficient: rank {rank}, unknowns {columns}")
        if condition >= condition_failure:
            errors.append(f"condition number {condition:.6g} exceeds failure threshold")
        elif condition >= condition_warning:
            warnings.append(f"condition number {condition:.6g} exceeds warning threshold")
        if rows == columns and rank == columns:
            currents = np.linalg.solve(matrix, rhs)
            method = "numpy_solve_with_svd_diagnostics"
        else:
            currents, _, _, _ = np.linalg.lstsq(matrix, rhs, rcond=None)
            method = "numpy_svd_lstsq"
    if errors and "method" not in locals():
        method = "not_solved"
    residual = matrix @ currents - rhs
    residual_norm = float(np.linalg.norm(residual))
    denominator = max(float(np.linalg.norm(rhs)), np.sqrt(rows) * abs(flux_span_hat), np.finfo(float).tiny)
    relative = residual_norm / denominator
    maximum = float(np.max(np.abs(residual)))
    rms = float(np.sqrt(np.mean(residual**2)))
    if not np.all(np.isfinite(currents)) or not np.all(np.isfinite(residual)):
        errors.append("current solution or residual contains NaN/Inf")
    if relative > relative_residual_failure:
        errors.append(f"relative residual {relative:.6g} exceeds failure threshold")
    success = not errors
    status = "success_with_warnings" if success and warnings else "success" if success else "failed_numerics"
    return PFCurrentSolution(
        method=method,
        currents_hat=np.asarray(currents, dtype=np.float64),
        response_matrix=matrix,
        rhs_hat=rhs,
        residual_hat=residual,
        residual_norm=residual_norm,
        relative_residual=relative,
        maximum_matching_error=maximum,
        rms_matching_error=rms,
        matrix_rank=rank,
        condition_number=condition,
        singular_values=np.asarray(singular_values, dtype=np.float64),
        rank_tolerance=float(rank_tolerance),
        success=success,
        status=status,
        warnings=tuple(warnings),
        errors=tuple(errors),
    )
