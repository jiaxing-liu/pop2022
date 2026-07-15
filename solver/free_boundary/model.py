"""Immutable numerical models for the exact experimental free-boundary path."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]
MODEL_ID = "solovev_free_boundary_fixed_ip_paxis"
FORMAT_VERSION = "1.0.0"


def readonly(values, *, dtype=np.float64):
    result = np.array(values, dtype=dtype, copy=True)
    result.setflags(write=False)
    return result


@dataclass(frozen=True)
class LinearSolveDiagnostics:
    absolute_residual: float
    relative_residual: float
    source_scale: float
    solution_scale: float
    success: bool
    status: str


@dataclass(frozen=True)
class AnchorCurrentInvariant:
    method_a: str
    method_b: str
    ray_counts_a: tuple[int, ...]
    ray_counts_b: tuple[int, ...]
    values_a_hat: FloatArray
    values_b_hat: FloatArray
    final_value_a_hat: float
    final_value_b_hat: float
    resolved_value_hat: float
    final_refinement_relative_change_a: float
    final_refinement_relative_change_b: float
    method_relative_difference: float
    legacy_grid_value_hat: float
    legacy_relative_difference: float
    maximum_relative_tolerance: float
    success: bool
    status: str
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.values_a_hat.shape != (len(self.ray_counts_a),):
            raise ValueError("path-A invariant history shape mismatch")
        if self.values_b_hat.shape != (len(self.ray_counts_b),):
            raise ValueError("path-B invariant history shape mismatch")
        if self.success and self.errors:
            raise ValueError("successful invariant cannot carry errors")


@dataclass(frozen=True)
class CutCellQuadrature:
    area_weights_hat2: FloatArray
    R_moment_weights_hat3: FloatArray
    inverse_R_moment_weights_hat: FloatArray
    nodal_fraction: FloatArray
    area_hat2: float
    R_moment_hat3: float
    inverse_R_moment_hat: float
    order: int

    def __post_init__(self) -> None:
        if self.area_weights_hat2.ndim != 2:
            raise ValueError("cut-cell arrays must be two-dimensional")
        if self.R_moment_weights_hat3.shape != self.area_weights_hat2.shape:
            raise ValueError("cut-cell R moment shape mismatch")
        if self.inverse_R_moment_weights_hat.shape != self.area_weights_hat2.shape:
            raise ValueError("cut-cell inverse-R moment shape mismatch")
        expected_nodes = (
            self.area_weights_hat2.shape[0] + 1,
            self.area_weights_hat2.shape[1] + 1,
        )
        if self.nodal_fraction.shape != expected_nodes:
            raise ValueError("cut-cell nodal fraction shape mismatch")
        arrays = (
            self.area_weights_hat2,
            self.R_moment_weights_hat3,
            self.inverse_R_moment_weights_hat,
            self.nodal_fraction,
        )
        if not all(np.all(np.isfinite(value)) for value in arrays):
            raise ValueError("cut-cell quadrature contains nonfinite values")
        if np.any(self.area_weights_hat2 < 0.0):
            raise ValueError("cut-cell area weights must be nonnegative")
        if np.any(self.nodal_fraction < -1.0e-14) or np.any(
            self.nodal_fraction > 1.0 + 1.0e-12
        ):
            raise ValueError("cut-cell nodal fractions must lie in [0,1]")


@dataclass(frozen=True)
class ManufacturedConvergenceRow:
    NR: int
    NZ: int
    maximum_error_hat: float
    rms_error_hat: float
    linear_relative_residual: float
    independent_residual_hat: float


@dataclass(frozen=True)
class ManufacturedConvergence:
    rows: tuple[ManufacturedConvergenceRow, ...]
    maximum_error_orders: tuple[float, ...]
    rms_error_orders: tuple[float, ...]
    minimum_required_order: float
    success: bool
    status: str
    errors: tuple[str, ...]
