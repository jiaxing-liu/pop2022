"""Immutable numerical models for the exact experimental free-boundary path."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from solver.reference.contour_geometry import Curve
from solver.response.model import PreviewBoundaryGeometry, PreviewCriticalPoint


FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]
MODEL_ID = "solovev_free_boundary_fixed_ip_paxis"
FORMAT_VERSION = "1.0.0"
FAILURE_STATUSES = frozenset(
    {
        "invalid_input",
        "anchor_invalid",
        "nonfinite_state",
        "linear_solve_failed",
        "nonlinear_not_converged",
        "continuation_step_underflow",
        "no_magnetic_axis",
        "multiple_axis_candidates",
        "no_closed_core",
        "no_separatrix",
        "multiple_x_candidates",
        "ambiguous_topology",
        "topology_changed",
        "limiter_contact",
        "domain_contact",
        "source_support_mismatch",
        "current_constraint_failed",
        "pressure_constraint_failed",
        "profile_invalid",
        "unsupported_flux_orientation",
        "outside_qualified_current_domain",
        "conditioning_failure",
    }
)


def readonly(values, *, dtype=np.float64):
    result = np.array(values, dtype=dtype, copy=True)
    result.setflags(write=False)
    return result


def _valid_identifier(value: str) -> bool:
    return len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def free_boundary_state_id(
    *,
    anchor_kind: str,
    exact_anchor_reference: str,
    forward_anchor_id: str,
    case_id: str,
    group_ids: tuple[str, ...],
    currents_hat: FloatArray,
    R_hat: FloatArray,
    Z_hat: FloatArray,
    psi_plasma_hat: FloatArray,
    psi_coils_hat: FloatArray,
    psi_total_hat: FloatArray,
    source_cell_weights_hat2: FloatArray,
    source_nodal_fraction: FloatArray,
    source_weighted_current_hat: FloatArray,
    physical_scalars: tuple[float, ...],
    boundary_points_hat: FloatArray,
) -> str:
    """Content address every physical quantity carried by an M5 state."""

    digest = hashlib.sha256()
    text_values = (
        MODEL_ID,
        FORMAT_VERSION,
        anchor_kind,
        exact_anchor_reference,
        forward_anchor_id,
        case_id,
        *group_ids,
    )
    byte_values = [value.encode("utf-8") for value in text_values]
    byte_values.extend(
        np.ascontiguousarray(value, dtype="<f8").tobytes()
        for value in (
            currents_hat,
            R_hat,
            Z_hat,
            psi_plasma_hat,
            psi_coils_hat,
            psi_total_hat,
            source_cell_weights_hat2,
            source_nodal_fraction,
            source_weighted_current_hat,
            np.asarray(physical_scalars, dtype=np.float64),
            boundary_points_hat,
        )
    )
    for value in byte_values:
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()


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


@dataclass(frozen=True)
class FreeBoundarySettings:
    R_min_hat: float = 0.82
    R_max_hat: float = 1.18
    Z_min_hat: float = -0.18
    Z_max_hat: float = 0.18
    NR: int = 129
    NZ: int = 131
    ray_count: int = 256
    ray_bracket_samples: int = 384
    cut_cell_order: int = 8
    refined_cut_cell_order: int = 12
    green_epsilon_hat2: float = 1.0e-12
    green_chunk_size: int = 32
    maximum_nonlinear_iterations: int = 400
    initial_damping: float = 0.04
    minimum_damping: float = 0.02
    maximum_damping: float = 0.15
    anderson_depth: int = 6
    anderson_beta: float = 0.7
    anderson_rcond: float = 1.0e-10
    anderson_maximum_step_over_span: float = 0.05
    anderson_residual_growth_limit: float = 5.0
    nonlinear_relative_flux_failure: float = 1.0e-8
    pde_relative_residual_failure: float = 1.0e-8
    green_boundary_relative_failure: float = 1.0e-8
    boundary_cache_relative_failure: float = 1.0e-10
    current_relative_failure: float = 1.0e-8
    pressure_relative_failure: float = 1.0e-8
    lcfs_relative_flux_failure: float = 1.0e-6
    source_support_relative_area_failure: float = 1.0e-3
    minimum_lcfs_margin_cells: float = 4.0
    maximum_path_step: float = 0.125
    minimum_path_step: float = 1.0 / 1024.0

    def __post_init__(self) -> None:
        finite = (
            self.R_min_hat,
            self.R_max_hat,
            self.Z_min_hat,
            self.Z_max_hat,
            self.green_epsilon_hat2,
            self.initial_damping,
            self.minimum_damping,
            self.maximum_damping,
            self.anderson_beta,
            self.anderson_rcond,
            self.anderson_maximum_step_over_span,
            self.anderson_residual_growth_limit,
            self.nonlinear_relative_flux_failure,
            self.pde_relative_residual_failure,
            self.green_boundary_relative_failure,
            self.boundary_cache_relative_failure,
            self.current_relative_failure,
            self.pressure_relative_failure,
            self.lcfs_relative_flux_failure,
            self.source_support_relative_area_failure,
            self.minimum_lcfs_margin_cells,
            self.maximum_path_step,
            self.minimum_path_step,
        )
        if not all(np.isfinite(value) for value in finite):
            raise ValueError("free-boundary settings must be finite")
        if not 0.0 < self.R_min_hat < self.R_max_hat:
            raise ValueError("free-boundary R domain is invalid")
        if not self.Z_min_hat < self.Z_max_hat or self.NR < 17 or self.NZ < 17:
            raise ValueError("free-boundary Z/grid domain is invalid")
        if self.NR == self.NZ:
            raise ValueError("qualified free-boundary grid must be non-square")
        if self.ray_count < 32 or self.ray_bracket_samples < 32:
            raise ValueError("free-boundary ray settings are too small")
        if self.cut_cell_order < 2 or self.refined_cut_cell_order <= self.cut_cell_order:
            raise ValueError("refined cut-cell order must exceed production order")
        if self.green_epsilon_hat2 < 0.0 or self.green_chunk_size < 1:
            raise ValueError("free-boundary Green settings are invalid")
        if self.maximum_nonlinear_iterations < 2:
            raise ValueError("maximum_nonlinear_iterations is too small")
        if self.anderson_depth < 2:
            raise ValueError("anderson_depth must be at least two")
        if not 0.0 < self.minimum_damping <= self.initial_damping <= self.maximum_damping <= 1.0:
            raise ValueError("free-boundary damping interval is invalid")
        positive = finite[8:]
        if not all(value > 0.0 for value in positive):
            raise ValueError("free-boundary thresholds/steps must be positive")
        if self.minimum_path_step > 1.0 / 1024.0:
            raise ValueError("minimum_path_step must be no larger than 1/1024")

    @property
    def R_hat(self) -> FloatArray:
        return readonly(np.linspace(self.R_min_hat, self.R_max_hat, self.NR))

    @property
    def Z_hat(self) -> FloatArray:
        return readonly(np.linspace(self.Z_min_hat, self.Z_max_hat, self.NZ))


@dataclass(frozen=True)
class EquilibriumTopology:
    axis: PreviewCriticalPoint
    x_points: tuple[PreviewCriticalPoint, ...]
    all_candidates: tuple[PreviewCriticalPoint, ...]
    limiting_x_point_index: int
    boundary: PreviewBoundaryGeometry


@dataclass(frozen=True)
class NonlinearIteration:
    iteration: int
    fixed_point_relative_update: float
    damping: float
    psi_axis_hat: float
    psi_boundary_hat: float
    flux_span_hat: float
    a_hat: float
    b_hat: float
    plasma_current_hat: float
    axis_R_hat: float
    axis_Z_hat: float
    limiting_x_R_hat: float
    limiting_x_Z_hat: float
    update_method: str
    accelerated_candidate_accepted: bool
    anderson_history_size: int


@dataclass(frozen=True)
class FreeBoundaryDiagnostics:
    nonlinear_iterations: int
    nonlinear_relative_update: float
    pde_residual_numerator: float
    pde_residual_denominator: float
    pde_relative_residual: float
    green_boundary_residual_numerator: float
    green_boundary_residual_denominator: float
    green_boundary_relative_residual: float
    boundary_cache_relative_error: float
    current_absolute_error_hat: float
    current_relative_error: float
    pde_source_current_hat: float
    cut_cell_current_hat: float
    boundary_moment_current_hat: float
    boundary_moment_current_relative_error: float
    pressure_absolute_error_hat: float
    pressure_relative_error: float
    lcfs_maximum_flux_error_hat: float
    lcfs_relative_flux_error: float
    source_support_area_mismatch_hat2: float
    source_support_relative_area_mismatch: float
    minimum_lcfs_margin_cells: float
    cut_cell_refinement_relative_area: float
    cut_cell_refinement_relative_current: float
    linear_solve_relative_residual: float
    up_down_symmetry_enforced: bool
    anderson_accepted_steps: int
    anderson_rejected_steps: int
    iteration_history: tuple[NonlinearIteration, ...]

    def __post_init__(self) -> None:
        scalar_values = tuple(
            value
            for name, value in vars(self).items()
            if name != "iteration_history" and not isinstance(value, bool)
        )
        if not all(np.isfinite(value) for value in scalar_values):
            raise ValueError("free-boundary diagnostics must be finite")
        if self.nonlinear_iterations != len(self.iteration_history):
            raise ValueError("free-boundary iteration count/history mismatch")


@dataclass(frozen=True)
class FreeBoundaryState:
    format_version: str
    model: str
    state_id: str
    anchor_kind: str
    forward_anchor_id: str
    exact_anchor_id: str
    parent_state_id: str | None
    case_id: str
    group_ids: tuple[str, ...]
    currents_hat: FloatArray
    R_hat: FloatArray
    Z_hat: FloatArray
    psi_plasma_hat: FloatArray
    psi_coils_hat: FloatArray
    psi_total_hat: FloatArray
    source_cell_weights_hat2: FloatArray
    source_nodal_fraction: FloatArray
    source_weighted_current_hat: FloatArray
    a_hat: float
    b_hat: float
    plasma_current_target_hat: float
    plasma_current_hat: float
    axis_pressure_target_hat: float
    boundary_pressure_hat: float
    boundary_f_hat: float
    presentation_gauge_offset_hat: float
    topology: EquilibriumTopology
    diagnostics: FreeBoundaryDiagnostics
    is_equilibrium: bool
    qualification_status: str
    exact_geqdsk_qualified: bool
    geqdsk_export_allowed: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.format_version != FORMAT_VERSION or self.model != MODEL_ID or not self.is_equilibrium:
            raise ValueError("free-boundary state model/truth flags are invalid")
        if self.exact_geqdsk_qualified or self.geqdsk_export_allowed:
            raise ValueError("M5 exact GEQDSK permission must remain false")
        if not self.success or self.status != "converged" or self.errors:
            raise ValueError("FreeBoundaryState represents successful states only")
        if self.qualification_status != "experimental_unqualified":
            raise ValueError("M5 state qualification status is invalid")
        if self.anchor_kind not in {"free_boundary_anchor", "continuation_state"}:
            raise ValueError("free-boundary anchor kind is invalid")
        if not _valid_identifier(self.forward_anchor_id) or not _valid_identifier(
            self.exact_anchor_id
        ):
            raise ValueError("free-boundary anchor identifiers are invalid")
        if self.anchor_kind == "free_boundary_anchor":
            if self.parent_state_id is not None or self.exact_anchor_id != self.state_id:
                raise ValueError("exact anchor self/parent identity is invalid")
            exact_reference = ""
        else:
            if self.parent_state_id is None or not _valid_identifier(self.parent_state_id):
                raise ValueError("continuation state requires a valid parent")
            exact_reference = self.exact_anchor_id
        if not self.case_id or not self.group_ids or len(set(self.group_ids)) != len(self.group_ids):
            raise ValueError("free-boundary case/group identity is invalid")
        if any(not value for value in self.group_ids):
            raise ValueError("free-boundary group identifiers must be non-empty")
        if self.R_hat.ndim != 1 or self.Z_hat.ndim != 1:
            raise ValueError("free-boundary coordinates must be vectors")
        if len(self.R_hat) == len(self.Z_hat) or self.R_hat[0] <= 0.0:
            raise ValueError("free-boundary state requires a non-square R>0 grid")
        if np.any(np.diff(self.R_hat) <= 0.0) or np.any(np.diff(self.Z_hat) <= 0.0):
            raise ValueError("free-boundary coordinates must increase")
        shape = (len(self.Z_hat), len(self.R_hat))
        for field in (self.psi_plasma_hat, self.psi_coils_hat, self.psi_total_hat):
            if field.shape != shape or not np.all(np.isfinite(field)):
                raise ValueError("free-boundary field shape/finiteness failure")
        if self.source_nodal_fraction.shape != shape:
            raise ValueError("source nodal fraction shape mismatch")
        cell_shape = (shape[0] - 1, shape[1] - 1)
        if self.source_cell_weights_hat2.shape != cell_shape:
            raise ValueError("source cell weight shape mismatch")
        if self.source_weighted_current_hat.shape != cell_shape:
            raise ValueError("source weighted current shape mismatch")
        if self.currents_hat.shape != (len(self.group_ids),):
            raise ValueError("free-boundary current vector shape mismatch")
        arrays = (
            self.currents_hat,
            self.R_hat,
            self.Z_hat,
            self.source_cell_weights_hat2,
            self.source_nodal_fraction,
            self.source_weighted_current_hat,
        )
        if not all(np.all(np.isfinite(value)) for value in arrays):
            raise ValueError("free-boundary state arrays must be finite")
        if any(value.flags.writeable for value in (*arrays, self.psi_plasma_hat, self.psi_coils_hat, self.psi_total_hat)):
            raise ValueError("free-boundary state arrays must be read-only")
        if not np.array_equal(self.psi_plasma_hat + self.psi_coils_hat, self.psi_total_hat):
            raise ValueError("free-boundary flux decomposition is inconsistent")
        scalars = (
            self.a_hat,
            self.b_hat,
            self.plasma_current_target_hat,
            self.plasma_current_hat,
            self.axis_pressure_target_hat,
            self.boundary_pressure_hat,
            self.boundary_f_hat,
            self.presentation_gauge_offset_hat,
        )
        if not all(np.isfinite(value) for value in scalars):
            raise ValueError("free-boundary physical scalars must be finite")
        expected_id = free_boundary_state_id(
            anchor_kind=self.anchor_kind,
            exact_anchor_reference=exact_reference,
            forward_anchor_id=self.forward_anchor_id,
            case_id=self.case_id,
            group_ids=self.group_ids,
            currents_hat=self.currents_hat,
            R_hat=self.R_hat,
            Z_hat=self.Z_hat,
            psi_plasma_hat=self.psi_plasma_hat,
            psi_coils_hat=self.psi_coils_hat,
            psi_total_hat=self.psi_total_hat,
            source_cell_weights_hat2=self.source_cell_weights_hat2,
            source_nodal_fraction=self.source_nodal_fraction,
            source_weighted_current_hat=self.source_weighted_current_hat,
            physical_scalars=scalars,
            boundary_points_hat=self.topology.boundary.curve.points_hat,
        )
        if self.state_id != expected_id:
            raise ValueError("free-boundary state content identifier mismatch")


@dataclass(frozen=True)
class FreeBoundaryFailure:
    format_version: str
    model: str
    case_id: str
    group_ids: tuple[str, ...]
    attempted_currents_hat: FloatArray
    path_progress: float
    last_accepted_state_id: str | None
    attempted_iterations: int
    is_equilibrium: bool
    qualification_status: str
    exact_geqdsk_qualified: bool
    geqdsk_export_allowed: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.format_version != FORMAT_VERSION or self.model != MODEL_ID or self.is_equilibrium or self.success:
            raise ValueError("free-boundary failure truth flags are invalid")
        if self.exact_geqdsk_qualified or self.geqdsk_export_allowed:
            raise ValueError("failed M5 result cannot export GEQDSK")
        if not self.errors:
            raise ValueError("failed M5 result requires an error")
        if self.qualification_status != "experimental_unqualified":
            raise ValueError("failed M5 result qualification status is invalid")
        if self.status not in FAILURE_STATUSES:
            raise ValueError("failed M5 result status is not stable")
        if self.attempted_currents_hat.shape != (len(self.group_ids),):
            raise ValueError("failed M5 current vector shape mismatch")
        if not np.isfinite(self.path_progress) or not 0.0 <= self.path_progress <= 1.0:
            raise ValueError("failed M5 path progress is invalid")
        if self.last_accepted_state_id is not None and not _valid_identifier(
            self.last_accepted_state_id
        ):
            raise ValueError("failed M5 last-state identifier is invalid")


@dataclass(frozen=True)
class BridgeDiagnostics:
    forward_anchor_id: str
    free_boundary_anchor_id: str
    axis_displacement_hat: float
    limiting_saddle_displacement_hat: float
    lcfs_bidirectional_distance_hat: float
    lcfs_relative_area_difference: float
    core_field_difference_over_forward_span: float
    a_relative_change: float
    b_relative_change: float
    success: bool
    status: str
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if not _valid_identifier(self.forward_anchor_id) or not _valid_identifier(
            self.free_boundary_anchor_id
        ):
            raise ValueError("bridge identifiers are invalid")
        values = (
            self.axis_displacement_hat,
            self.limiting_saddle_displacement_hat,
            self.lcfs_bidirectional_distance_hat,
            self.lcfs_relative_area_difference,
            self.core_field_difference_over_forward_span,
            self.a_relative_change,
            self.b_relative_change,
        )
        if not all(np.isfinite(value) and value >= 0.0 for value in values):
            raise ValueError("bridge diagnostics must be finite and nonnegative")
        if self.success != (not self.errors):
            raise ValueError("bridge success/errors are inconsistent")


@dataclass(frozen=True)
class ContinuationAttempt:
    target_progress: float
    step_size: float
    accepted: bool
    status: str
    nonlinear_iterations: int
    state_id: str | None
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if not np.isfinite(self.target_progress) or not 0.0 < self.target_progress <= 1.0:
            raise ValueError("continuation attempt target is invalid")
        if not np.isfinite(self.step_size) or self.step_size <= 0.0:
            raise ValueError("continuation attempt step is invalid")
        if self.accepted:
            if self.state_id is None or not _valid_identifier(self.state_id) or self.errors:
                raise ValueError("accepted continuation attempt is inconsistent")
        elif self.state_id is not None or not self.errors:
            raise ValueError("rejected continuation attempt is inconsistent")


@dataclass(frozen=True)
class ContinuationResult:
    format_version: str
    model: str
    anchor_id: str
    requested_currents_hat: FloatArray
    final_state: FreeBoundaryState | None
    failure: FreeBoundaryFailure | None
    attempts: tuple[ContinuationAttempt, ...]
    completed_progress: float
    is_equilibrium: bool
    qualification_status: str
    exact_geqdsk_qualified: bool
    geqdsk_export_allowed: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.format_version != FORMAT_VERSION or self.model != MODEL_ID or self.exact_geqdsk_qualified or self.geqdsk_export_allowed:
            raise ValueError("continuation model/export flags are invalid")
        if self.qualification_status != "experimental_unqualified" or not _valid_identifier(
            self.anchor_id
        ):
            raise ValueError("continuation qualification/anchor identity is invalid")
        if self.success:
            if self.final_state is None or self.failure is not None or not self.is_equilibrium:
                raise ValueError("successful continuation payload is inconsistent")
            if self.status != "converged" or self.errors or self.completed_progress != 1.0:
                raise ValueError("successful continuation must complete exactly s=1")
            if not np.all(np.isfinite(self.requested_currents_hat)) or not np.array_equal(
                self.requested_currents_hat, self.final_state.currents_hat
            ):
                raise ValueError("successful continuation requested/final currents differ")
            if self.final_state.exact_anchor_id != self.anchor_id:
                raise ValueError("successful continuation exact-anchor identity differs")
            if self.attempts:
                final_attempt = self.attempts[-1]
                if (
                    not final_attempt.accepted
                    or final_attempt.target_progress != 1.0
                    or final_attempt.state_id != self.final_state.state_id
                ):
                    raise ValueError("successful continuation attempt history is incomplete")
        else:
            if self.final_state is not None or self.failure is None or self.is_equilibrium:
                raise ValueError("failed continuation must not carry stale equilibrium")
            if self.status != self.failure.status or self.errors != self.failure.errors:
                raise ValueError("failed continuation/failure diagnostics differ")
            if self.completed_progress != self.failure.path_progress:
                raise ValueError("failed continuation progress differs from failure")
