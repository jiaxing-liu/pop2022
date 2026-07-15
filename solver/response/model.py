"""Immutable models for the non-equilibrium frozen-source preview."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
from numpy.typing import NDArray

from solver.reference.contour_geometry import Curve


FloatArray = NDArray[np.float64]
MODEL_ID = "frozen_source_preview"
FORMAT_VERSION = "1.0.0"


@dataclass(frozen=True)
class PreviewSettings:
    ray_count: int = 180
    ray_bracket_samples: int = 256
    root_flux_tolerance_hat: float = 2.0e-10
    critical_gradient_tolerance_hat: float = 1.0e-9
    critical_assignment_ambiguity_ratio: float = 1.25
    critical_maximum_seed_displacement_hat: float = 0.03
    hessian_condition_warning: float = 1.0e6
    hessian_condition_failure: float = 1.0e10
    minimum_domain_margin_cells: float = 2.0
    finite_difference_flux_fraction: float = 1.0e-5
    finite_difference_max_refinements: int = 4
    implicit_fd_relative_tolerance: float = 5.0e-3
    implicit_fd_absolute_tolerance: float = 1.0e-5
    trust_flux_fraction: float = 2.0e-2
    trust_displacement_fraction: float = 2.5e-1
    heldout_response_absolute_tolerance: float = 1.0e-9

    def __post_init__(self) -> None:
        if self.ray_count < 16 or self.ray_bracket_samples < 16:
            raise ValueError("ray_count and ray_bracket_samples must be at least 16")
        if self.finite_difference_max_refinements < 1:
            raise ValueError("finite_difference_max_refinements must be positive")
        positive = (
            self.root_flux_tolerance_hat,
            self.critical_gradient_tolerance_hat,
            self.critical_assignment_ambiguity_ratio,
            self.critical_maximum_seed_displacement_hat,
            self.hessian_condition_warning,
            self.hessian_condition_failure,
            self.minimum_domain_margin_cells,
            self.finite_difference_flux_fraction,
            self.implicit_fd_relative_tolerance,
            self.implicit_fd_absolute_tolerance,
            self.trust_flux_fraction,
            self.trust_displacement_fraction,
            self.heldout_response_absolute_tolerance,
        )
        if not all(np.isfinite(value) and value > 0.0 for value in positive):
            raise ValueError("preview settings must be finite and positive")
        if self.critical_assignment_ambiguity_ratio <= 1.0:
            raise ValueError("critical assignment ambiguity ratio must exceed one")
        if self.hessian_condition_warning >= self.hessian_condition_failure:
            raise ValueError("Hessian warning threshold must be below failure threshold")
        if self.finite_difference_flux_fraction >= self.trust_flux_fraction:
            raise ValueError("finite-difference forcing must be below trust forcing")
        if not 0.0 < self.trust_displacement_fraction < 1.0:
            raise ValueError("trust displacement fraction must lie between zero and one")

    @classmethod
    def from_mapping(cls, value: Mapping[str, object] | None) -> "PreviewSettings":
        if value is None:
            return cls()
        if not isinstance(value, Mapping):
            raise ValueError("preview settings must be an object")
        unknown = set(value) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown preview settings: {sorted(unknown)}")
        return cls(**{key: value[key] for key in value})


@dataclass(frozen=True)
class PreviewCriticalPoint:
    id: str
    R_hat: float
    Z_hat: float
    psi_hat: float
    gradient_hat: FloatArray
    gradient_norm: float
    hessian_hat: FloatArray
    hessian_eigenvalues: FloatArray
    hessian_determinant: float
    hessian_condition_number: float
    classification: str
    seed_distance_hat: float
    assignment_margin_ratio: float

    def __post_init__(self) -> None:
        if not self.id or self.classification not in {
            "minimum",
            "maximum",
            "saddle",
            "degenerate",
        }:
            raise ValueError("invalid preview critical point")
        if self.gradient_hat.shape != (2,) or self.hessian_hat.shape != (2, 2):
            raise ValueError("critical gradient/Hessian shapes are invalid")
        if self.hessian_eigenvalues.shape != (2,):
            raise ValueError("critical Hessian eigenvalue shape is invalid")


@dataclass(frozen=True)
class PreviewBoundaryGeometry:
    curve: Curve
    psi_axis_hat: float
    psi_boundary_hat: float
    flux_span_hat: float
    inner_midplane_R_hat: float
    outer_midplane_R_hat: float
    top_point_hat: tuple[float, float]
    bottom_point_hat: tuple[float, float]
    major_radius_hat: float
    minor_radius_hat: float
    elongation: float
    upper_triangularity: float
    lower_triangularity: float
    area_hat2: float
    perimeter_hat: float
    maximum_flux_error_hat: float
    domain_margin_cells: float


@dataclass(frozen=True)
class PreviewDiagnostics:
    field_superposition_maximum_error_hat: float
    plasma_unchanged: bool
    candidate_count: int
    extremum_candidate_count: int
    saddle_candidate_count: int
    minimum_absolute_hessian_eigenvalue: float
    maximum_hessian_condition_number: float
    minimum_assignment_margin_ratio: float
    coil_flux_forcing_ratio: float
    per_group_trust_radii_hat: FloatArray
    ellipsoidal_trust_norm: float
    forcing_trust_norm: float
    displacement_trust_norm: float
    normalized_trust_norm: float
    within_linear_trust_region: bool
    interpolation_heldout_maximum_error_hat: float


@dataclass(frozen=True)
class FrozenSourcePreview:
    format_version: str
    model: str
    is_equilibrium: bool
    geqdsk_export_allowed: bool
    anchor_id: str
    anchor_kind: str
    case_id: str
    group_ids: tuple[str, ...]
    baseline_currents_hat: FloatArray
    delta_currents_hat: FloatArray
    currents_hat: FloatArray
    R_hat: FloatArray | None
    Z_hat: FloatArray | None
    psi_anchor_hat: FloatArray | None
    psi_delta_coils_hat: FloatArray | None
    psi_preview_hat: FloatArray | None
    axis: PreviewCriticalPoint | None
    x_points: tuple[PreviewCriticalPoint, ...]
    limiting_x_point_index: int
    boundary: PreviewBoundaryGeometry | None
    observables: Mapping[str, float]
    diagnostics: PreviewDiagnostics | None
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.model != MODEL_ID or self.is_equilibrium or self.geqdsk_export_allowed:
            raise ValueError("preview truth/export flags are immutable")
        if self.format_version.split(".", 1)[0] != FORMAT_VERSION.split(".", 1)[0]:
            raise ValueError("unsupported preview format version")
        vectors = (self.baseline_currents_hat, self.delta_currents_hat, self.currents_hat)
        if any(vector.shape != (len(self.group_ids),) for vector in vectors):
            raise ValueError("preview current vectors do not match group ids")
        payload = (self.R_hat, self.Z_hat, self.psi_anchor_hat, self.psi_delta_coils_hat,
                   self.psi_preview_hat, self.axis, self.boundary, self.diagnostics)
        if self.success:
            if any(value is None for value in payload):
                raise ValueError("successful preview requires a complete field/geometry payload")
            assert self.R_hat is not None and self.Z_hat is not None
            field_shape = (len(self.Z_hat), len(self.R_hat))
            for field in (self.psi_anchor_hat, self.psi_delta_coils_hat, self.psi_preview_hat):
                assert field is not None
                if field.shape != field_shape or not np.all(np.isfinite(field)):
                    raise ValueError("successful preview contains invalid field arrays")
            if self.errors:
                raise ValueError("successful preview cannot contain fatal errors")
        else:
            if any(value is not None for value in payload):
                raise ValueError("failed preview must not carry stale field/geometry payload")


@dataclass(frozen=True)
class ResponseJacobian:
    model: str
    is_equilibrium: bool
    geqdsk_export_allowed: bool
    anchor_id: str
    group_ids: tuple[str, ...]
    observable_names: tuple[str, ...]
    implicit_hat_per_current: FloatArray
    finite_difference_hat_per_current: FloatArray
    richardson_error_hat_per_current: FloatArray
    analytic_mask: NDArray[np.bool_]
    finite_difference_steps_hat: FloatArray
    per_group_trust_radii_hat: FloatArray
    maximum_analytic_absolute_difference: float
    maximum_analytic_scaled_difference: float
    maximum_finite_difference_scaled_error: float
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        shape = (len(self.observable_names), len(self.group_ids))
        for matrix in (
            self.implicit_hat_per_current,
            self.finite_difference_hat_per_current,
            self.richardson_error_hat_per_current,
        ):
            if matrix.shape != shape:
                raise ValueError("response Jacobian matrix shape mismatch")
        if self.analytic_mask.shape != (len(self.observable_names),):
            raise ValueError("response analytic mask shape mismatch")
        if self.finite_difference_steps_hat.shape != (len(self.group_ids),):
            raise ValueError("finite-difference step shape mismatch")
        if self.per_group_trust_radii_hat.shape != (len(self.group_ids),):
            raise ValueError("trust-radius shape mismatch")
        if self.model != MODEL_ID or self.is_equilibrium or self.geqdsk_export_allowed:
            raise ValueError("response Jacobian truth/export flags are immutable")
