"""Plasma, PF-coil, total, and analytic flux on one explicit R-Z grid."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.reference.coefficient_solver import CoefficientProblem, CoefficientSolution
from solver.reference.coil_response import CurrentGroup, Filament, coil_flux_at_points
from solver.reference.contour_geometry import Curve
from solver.reference.flux_grid import GridSpec
from solver.reference.plasma_current import PlasmaSource, plasma_flux_at_points, points_in_polygon
from solver.reference.solovev_basis import flux


FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class FluxComponents:
    spec: GridSpec
    R_hat: FloatArray
    Z_hat: FloatArray
    psi_plasma_hat: FloatArray
    psi_coils_hat: FloatArray
    psi_total_hat: FloatArray
    psi_analytic_hat: FloatArray
    inside_lcfs: NDArray[np.bool_]
    maximum_decomposition_error_hat: float
    maximum_interior_analytic_error_hat: float
    rms_interior_analytic_error_hat: float

    def __post_init__(self) -> None:
        field_shape = (self.spec.NZ, self.spec.NR)
        if self.R_hat.shape != (self.spec.NR,) or self.Z_hat.shape != (self.spec.NZ,):
            raise ValueError("flux-component coordinate vector has the wrong shape")
        fields = (
            self.psi_plasma_hat,
            self.psi_coils_hat,
            self.psi_total_hat,
            self.psi_analytic_hat,
        )
        if any(field.shape != field_shape for field in fields):
            raise ValueError("every flux component must have shape (NZ, NR)")
        if self.inside_lcfs.shape != field_shape:
            raise ValueError("inside-LCFS mask must have shape (NZ, NR)")
        if not all(np.all(np.isfinite(field)) for field in fields):
            raise ValueError("flux components contain NaN or Inf")


@dataclass(frozen=True)
class SurfaceFluxDiagnostics:
    name: str
    target_hat: float
    R_hat: FloatArray
    Z_hat: FloatArray
    psi_plasma_hat: FloatArray
    psi_coils_hat: FloatArray
    psi_total_hat: FloatArray
    error_hat: FloatArray
    residual_norm: float
    relative_residual: float
    maximum_error_hat: float
    maximum_relative_to_span: float
    rms_error_hat: float

    def __post_init__(self) -> None:
        shape = self.R_hat.shape
        arrays = (
            self.Z_hat,
            self.psi_plasma_hat,
            self.psi_coils_hat,
            self.psi_total_hat,
            self.error_hat,
        )
        if self.R_hat.ndim != 1 or any(array.shape != shape for array in arrays):
            raise ValueError("surface diagnostic arrays must be one-dimensional and aligned")
        if not all(np.all(np.isfinite(array)) for array in (self.R_hat, *arrays)):
            raise ValueError("surface diagnostic contains NaN or Inf")


def evaluate_surface_flux(
    name: str,
    curve: Curve,
    *,
    target_hat: float,
    flux_span_hat: float,
    source: PlasmaSource,
    filaments: tuple[Filament, ...],
    groups: tuple[CurrentGroup, ...],
    currents_hat: ArrayLike,
    epsilon_hat2: float,
    chunk_size: int = 128,
) -> SurfaceFluxDiagnostics:
    if not np.isfinite(target_hat) or not np.isfinite(flux_span_hat) or flux_span_hat == 0.0:
        raise ValueError("surface target and nonzero flux span must be finite")
    R_hat = np.asarray(curve.points_hat[:, 0], dtype=np.float64)
    Z_hat = np.asarray(curve.points_hat[:, 1], dtype=np.float64)
    plasma = plasma_flux_at_points(
        source,
        R_hat,
        Z_hat,
        epsilon_hat2=epsilon_hat2,
        chunk_size=chunk_size,
    )
    coils = coil_flux_at_points(R_hat, Z_hat, filaments, groups, currents_hat)
    total = plasma + coils
    error = total - target_hat
    residual_norm = float(np.linalg.norm(error))
    denominator = max(
        float(np.linalg.norm(np.full(error.shape, target_hat))),
        np.sqrt(len(error)) * abs(flux_span_hat),
        np.finfo(float).tiny,
    )
    return SurfaceFluxDiagnostics(
        name=name,
        target_hat=float(target_hat),
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_plasma_hat=np.asarray(plasma, dtype=np.float64),
        psi_coils_hat=np.asarray(coils, dtype=np.float64),
        psi_total_hat=np.asarray(total, dtype=np.float64),
        error_hat=np.asarray(error, dtype=np.float64),
        residual_norm=residual_norm,
        relative_residual=residual_norm / denominator,
        maximum_error_hat=float(np.max(np.abs(error))),
        maximum_relative_to_span=float(np.max(np.abs(error)) / abs(flux_span_hat)),
        rms_error_hat=float(np.sqrt(np.mean(error**2))),
    )


def compute_flux_components(
    problem: CoefficientProblem,
    coefficient_solution: CoefficientSolution,
    source: PlasmaSource,
    filaments: tuple[Filament, ...],
    groups: tuple[CurrentGroup, ...],
    currents_hat: ArrayLike,
    lcfs: Curve,
    spec: GridSpec,
    *,
    epsilon_hat2: float,
    chunk_size: int = 128,
) -> FluxComponents:
    R_hat = spec.R_hat
    Z_hat = spec.Z_hat
    RR, ZZ = np.meshgrid(R_hat, Z_hat, indexing="xy")
    plasma = plasma_flux_at_points(
        source,
        RR,
        ZZ,
        epsilon_hat2=epsilon_hat2,
        chunk_size=chunk_size,
    )
    coils = coil_flux_at_points(RR, ZZ, filaments, groups, currents_hat)
    total = plasma + coils
    analytic = np.asarray(
        flux(
            RR,
            ZZ,
            problem.a_hat,
            problem.b_hat,
            coefficient_solution.coefficients_hat,
            problem.basis_indices,
        ),
        dtype=np.float64,
    )
    inside = points_in_polygon(RR, ZZ, lcfs.points_hat)
    if not np.any(inside):
        raise ValueError("output grid has no nodes inside the LCFS")
    decomposition_error = float(np.max(np.abs(total - (plasma + coils))))
    interior_error = total[inside] - analytic[inside]
    return FluxComponents(
        spec=spec,
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_plasma_hat=np.asarray(plasma, dtype=np.float64),
        psi_coils_hat=np.asarray(coils, dtype=np.float64),
        psi_total_hat=np.asarray(total, dtype=np.float64),
        psi_analytic_hat=analytic,
        inside_lcfs=inside,
        maximum_decomposition_error_hat=decomposition_error,
        maximum_interior_analytic_error_hat=float(np.max(np.abs(interior_error))),
        rms_interior_analytic_error_hat=float(np.sqrt(np.mean(interior_error**2))),
    )
