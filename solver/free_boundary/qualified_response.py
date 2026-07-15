"""M7 truth-preserving product wrapper for the accepted M6 current domain."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import SupportedCurrentDomain, load_supported_domain
from solver.free_boundary.model import (
    MODEL_ID,
    ContinuationResult,
    FreeBoundaryState,
    readonly,
)
from solver.free_boundary.nonlinear import FreeBoundarySolver


FloatArray = NDArray[np.float64]
FORMAT_VERSION = "1.0.0"
QUALIFICATION_STATUS = "qualified_local_v1"
RESPONSE_EFFECT_SIGNIFICANCE_FRACTION = 1.0e-10
MAX_H_H2_SCALED_DIFFERENCE = 5.0e-2


def _valid_sha256(value: str) -> bool:
    return len(value) == 64 and all(
        character in "0123456789abcdef" for character in value
    )


def exact_observables(state: FreeBoundaryState) -> Mapping[str, float]:
    """Return the transport-neutral geometry vector from one exact state."""

    topology = state.topology
    axis = topology.axis
    boundary = topology.boundary
    values: dict[str, float] = {
        "axis_R_hat": axis.R_hat,
        "axis_Z_hat": axis.Z_hat,
        "psi_axis_hat": axis.psi_hat,
    }
    for index, point in enumerate(topology.x_points):
        values[f"x{index}_R_hat"] = point.R_hat
        values[f"x{index}_Z_hat"] = point.Z_hat
        values[f"psi_x{index}_hat"] = point.psi_hat
    values.update(
        {
            "inner_midplane_R_hat": boundary.inner_midplane_R_hat,
            "outer_midplane_R_hat": boundary.outer_midplane_R_hat,
            "top_R_hat": boundary.top_point_hat[0],
            "top_Z_hat": boundary.top_point_hat[1],
            "bottom_R_hat": boundary.bottom_point_hat[0],
            "bottom_Z_hat": boundary.bottom_point_hat[1],
            "major_radius_hat": boundary.major_radius_hat,
            "minor_radius_hat": boundary.minor_radius_hat,
            "elongation": boundary.elongation,
            "upper_triangularity": boundary.upper_triangularity,
            "lower_triangularity": boundary.lower_triangularity,
            "area_hat2": boundary.area_hat2,
            "perimeter_hat": boundary.perimeter_hat,
            "flux_span_hat": boundary.flux_span_hat,
        }
    )
    if not all(np.isfinite(value) for value in values.values()):
        raise ValueError("nonfinite_state:exact_observables")
    return MappingProxyType(values)


@dataclass(frozen=True)
class QualifiedEquilibriumResult:
    format_version: str
    model: str
    qualification_status: str
    domain_certificate_id: str
    requested_currents_hat: FloatArray | None
    state: FreeBoundaryState | None
    continuation: ContinuationResult | None
    observables: Mapping[str, float]
    is_equilibrium: bool
    exact_geqdsk_qualified: bool
    geqdsk_export_allowed: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.format_version != FORMAT_VERSION or self.model != MODEL_ID:
            raise ValueError("qualified response model/version mismatch")
        if self.qualification_status != QUALIFICATION_STATUS:
            raise ValueError("qualified response status mismatch")
        if self.success:
            if (
                self.state is None
                or self.continuation is None
                or not self.continuation.success
                or self.requested_currents_hat is None
                or not np.array_equal(self.requested_currents_hat, self.state.currents_hat)
                or not self.is_equilibrium
                or not self.exact_geqdsk_qualified
                or not self.geqdsk_export_allowed
                or self.errors
                or not self.observables
            ):
                raise ValueError("successful qualified response payload is inconsistent")
        elif (
            self.state is not None
            or self.is_equilibrium
            or self.exact_geqdsk_qualified
            or self.geqdsk_export_allowed
            or self.observables
            or not self.errors
        ):
            raise ValueError("failed qualified response carries stale or false-success data")


@dataclass(frozen=True)
class ExactResponseTable:
    format_version: str
    model: str
    qualification_status: str
    domain_certificate_id: str
    exact_anchor_id: str
    group_ids: tuple[str, ...]
    observable_names: tuple[str, ...]
    normalized_radius_h: float
    normalized_radius_h2: float
    derivative_h_hat_per_current: FloatArray | None
    derivative_h2_hat_per_current: FloatArray | None
    h_h2_absolute_difference: FloatArray | None
    h_h2_scaled_difference: FloatArray | None
    significant_response_mask: NDArray[np.bool_] | None
    response_effect_significance_fraction: float
    endpoint_state_ids: Mapping[str, tuple[str, str, str, str]]
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        shape = (len(self.observable_names), len(self.group_ids))
        matrices = (
            self.derivative_h_hat_per_current,
            self.derivative_h2_hat_per_current,
            self.h_h2_absolute_difference,
            self.h_h2_scaled_difference,
        )
        if self.success:
            if (
                self.format_version != FORMAT_VERSION
                or self.model != MODEL_ID
                or self.qualification_status != QUALIFICATION_STATUS
                or not _valid_sha256(self.domain_certificate_id)
                or not _valid_sha256(self.exact_anchor_id)
                or not self.group_ids
                or len(set(self.group_ids)) != len(self.group_ids)
                or not self.observable_names
                or len(set(self.observable_names)) != len(self.observable_names)
                or not np.isfinite(self.normalized_radius_h)
                or not np.isfinite(self.normalized_radius_h2)
                or self.normalized_radius_h <= 0.0
                or self.normalized_radius_h2 != 0.5 * self.normalized_radius_h
                or self.response_effect_significance_fraction
                != RESPONSE_EFFECT_SIGNIFICANCE_FRACTION
                or self.status != "qualified_exact_response"
            ):
                raise ValueError("successful exact response metadata is inconsistent")
            if any(value is None for value in matrices) or self.errors:
                raise ValueError("successful exact response table is incomplete")
            if any(
                value.shape != shape
                or not np.all(np.isfinite(value))
                or value.flags.writeable
                for value in matrices
            ):
                raise ValueError("exact response table matrix shape/finiteness failure")
            assert self.h_h2_absolute_difference is not None
            assert self.h_h2_scaled_difference is not None
            assert self.derivative_h_hat_per_current is not None
            assert self.derivative_h2_hat_per_current is not None
            if (
                np.any(self.h_h2_absolute_difference < 0.0)
                or np.any(self.h_h2_scaled_difference < 0.0)
                or not np.array_equal(
                    self.h_h2_absolute_difference,
                    np.abs(
                        self.derivative_h_hat_per_current
                        - self.derivative_h2_hat_per_current
                    ),
                )
                or float(np.max(self.h_h2_scaled_difference))
                >= MAX_H_H2_SCALED_DIFFERENCE
            ):
                raise ValueError("exact response derived matrices are inconsistent")
            if (
                self.significant_response_mask is None
                or self.significant_response_mask.shape != shape
                or self.significant_response_mask.dtype != np.bool_
                or self.significant_response_mask.flags.writeable
            ):
                raise ValueError("exact response significance-mask shape failure")
            if set(self.endpoint_state_ids) != set(self.group_ids):
                raise ValueError("exact response endpoint IDs are incomplete")
            if any(
                len(values) != 4
                or len(set(values)) != 4
                or any(not _valid_sha256(value) for value in values)
                for values in self.endpoint_state_ids.values()
            ):
                raise ValueError("exact response endpoint IDs are not four distinct states")
        elif (
            any(value is not None for value in matrices)
            or self.significant_response_mask is not None
            or self.endpoint_state_ids
            or self.status == "qualified_exact_response"
            or not self.errors
        ):
            raise ValueError("failed exact response table carries stale numerical payload")


class QualifiedResponseEngine:
    """Bind exact solves to one persisted M6 certificate and immutable anchor."""

    def __init__(
        self,
        solver: FreeBoundarySolver,
        anchor: FreeBoundaryState,
        domain_certificate_path: str | Path,
    ) -> None:
        self.solver = solver
        self.anchor = anchor
        self.domain_certificate_path = Path(domain_certificate_path)
        self.domain: SupportedCurrentDomain = load_supported_domain(self.domain_certificate_path)
        if (
            self.domain.status != QUALIFICATION_STATUS
            or not self.domain.production_ready
            or not self.domain.exact_geqdsk_qualified
        ):
            raise ValueError("anchor_invalid:domain_not_M6_export_qualified")
        self.domain.require_state(anchor)
        if not np.array_equal(anchor.currents_hat, self.domain.baseline_currents_hat):
            raise ValueError("anchor_invalid:domain_baseline_currents")
        self.group_ids = anchor.group_ids
        self._cache: dict[bytes, QualifiedEquilibriumResult] = {}

    def _failure(
        self,
        status: str,
        error: str,
        *,
        requested: FloatArray | None = None,
        continuation: ContinuationResult | None = None,
    ) -> QualifiedEquilibriumResult:
        return QualifiedEquilibriumResult(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            qualification_status=QUALIFICATION_STATUS,
            domain_certificate_id=self.domain.certificate_id,
            requested_currents_hat=None if requested is None else readonly(requested),
            state=None,
            continuation=continuation,
            observables={},
            is_equilibrium=False,
            exact_geqdsk_qualified=False,
            geqdsk_export_allowed=False,
            success=False,
            status=status,
            warnings=(),
            errors=(error,),
        )

    def _coerce(self, value: ArrayLike | Mapping[str, float], *, is_delta: bool) -> FloatArray:
        if isinstance(value, Mapping):
            if set(value) != set(self.group_ids):
                raise ValueError("invalid_input:current_group_keys")
            result = np.asarray([value[name] for name in self.group_ids], dtype=np.float64)
        else:
            result = np.asarray(value, dtype=np.float64)
        if result.shape != (len(self.group_ids),) or not np.all(np.isfinite(result)):
            raise ValueError("invalid_input:current_vector")
        return readonly(self.anchor.currents_hat + result if is_delta else result)

    def solve(
        self,
        value: ArrayLike | Mapping[str, float],
        *,
        is_delta: bool = True,
    ) -> QualifiedEquilibriumResult:
        try:
            requested = self._coerce(value, is_delta=is_delta)
            self.domain.require(requested)
        except ValueError as error:
            message = str(error)
            return self._failure(message.split(":", 1)[0], message)
        key = np.ascontiguousarray(requested, dtype="<f8").tobytes()
        if key in self._cache:
            return self._cache[key]
        continuation = continue_currents(
            self.solver,
            self.anchor,
            requested,
            supported_domain=self.domain,
        )
        if not continuation.success or continuation.final_state is None:
            result = self._failure(
                continuation.status,
                "; ".join(continuation.errors),
                requested=requested,
                continuation=continuation,
            )
        else:
            state = continuation.final_state
            self.domain.require_state(state)
            result = QualifiedEquilibriumResult(
                format_version=FORMAT_VERSION,
                model=MODEL_ID,
                qualification_status=QUALIFICATION_STATUS,
                domain_certificate_id=self.domain.certificate_id,
                requested_currents_hat=readonly(requested),
                state=state,
                continuation=continuation,
                observables=exact_observables(state),
                is_equilibrium=True,
                exact_geqdsk_qualified=True,
                geqdsk_export_allowed=True,
                success=True,
                status="qualified_exact",
                warnings=(
                    "GEQDSK export additionally requires the persisted M6 report and external-validation evidence",
                ),
                errors=(),
            )
        self._cache[key] = result
        return result

    def centered_response(
        self,
        group_ids: Sequence[str],
        *,
        normalized_radius_h: float = 0.01,
    ) -> ExactResponseTable:
        selected = tuple(group_ids)
        if not selected or len(set(selected)) != len(selected) or any(
            group not in self.group_ids for group in selected
        ):
            return self._response_failure(selected, normalized_radius_h, "invalid_input:response_groups")
        if (
            not np.isfinite(normalized_radius_h)
            or normalized_radius_h <= 0.0
            or normalized_radius_h >= self.domain.normalized_radius
        ):
            return self._response_failure(selected, normalized_radius_h, "invalid_input:response_radius")
        names = tuple(exact_observables(self.anchor))
        derivative_h = np.empty((len(names), len(selected)), dtype=np.float64)
        derivative_h2 = np.empty_like(derivative_h)
        endpoint_ids: dict[str, tuple[str, str, str, str]] = {}
        radii = (normalized_radius_h, 0.5 * normalized_radius_h)
        for column, group in enumerate(selected):
            index = self.group_ids.index(group)
            endpoints: list[QualifiedEquilibriumResult] = []
            for radius in radii:
                for sign in (1.0, -1.0):
                    delta = np.zeros(len(self.group_ids), dtype=np.float64)
                    delta[index] = sign * radius * self.domain.per_group_scale_hat[index]
                    result = self.solve(delta)
                    if not result.success or result.state is None:
                        return self._response_failure(
                            selected,
                            normalized_radius_h,
                            f"failed_validation:{group}:radius={radius}:sign={int(sign)}:{result.status}",
                        )
                    endpoints.append(result)
            plus_h, minus_h, plus_h2, minus_h2 = endpoints
            values = [
                np.asarray([item.observables[name] for name in names], dtype=np.float64)
                for item in endpoints
            ]
            step_h = normalized_radius_h * self.domain.per_group_scale_hat[index]
            step_h2 = 0.5 * step_h
            derivative_h[:, column] = (values[0] - values[1]) / (2.0 * step_h)
            derivative_h2[:, column] = (values[2] - values[3]) / (2.0 * step_h2)
            endpoint_ids[group] = (
                plus_h.state.state_id,
                minus_h.state.state_id,
                plus_h2.state.state_id,
                minus_h2.state.state_id,
            )
        try:
            absolute, scaled, significant, significance_fraction = (
                self.classify_response_consistency(
                    selected,
                    normalized_radius_h=normalized_radius_h,
                    derivative_h=derivative_h,
                    derivative_h2=derivative_h2,
                )
            )
        except ValueError as error:
            return self._response_failure(
                selected, normalized_radius_h, str(error)
            )
        return ExactResponseTable(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            qualification_status=QUALIFICATION_STATUS,
            domain_certificate_id=self.domain.certificate_id,
            exact_anchor_id=self.anchor.state_id,
            group_ids=selected,
            observable_names=names,
            normalized_radius_h=float(normalized_radius_h),
            normalized_radius_h2=float(0.5 * normalized_radius_h),
            derivative_h_hat_per_current=readonly(derivative_h),
            derivative_h2_hat_per_current=readonly(derivative_h2),
            h_h2_absolute_difference=readonly(absolute),
            h_h2_scaled_difference=readonly(scaled),
            significant_response_mask=readonly(significant, dtype=bool),
            response_effect_significance_fraction=significance_fraction,
            endpoint_state_ids=MappingProxyType(endpoint_ids),
            success=True,
            status="qualified_exact_response",
            warnings=("h/h2 difference is a truncation indicator, not a strict order proof",),
            errors=(),
        )

    def classify_response_consistency(
        self,
        group_ids: Sequence[str],
        *,
        normalized_radius_h: float,
        derivative_h: ArrayLike,
        derivative_h2: ArrayLike,
    ) -> tuple[FloatArray, FloatArray, NDArray[np.bool_], float]:
        """Classify h/h2 agreement without dividing symmetry zeros by noise."""

        selected = tuple(group_ids)
        names = tuple(exact_observables(self.anchor))
        shape = (len(names), len(selected))
        first = np.asarray(derivative_h, dtype=np.float64)
        second = np.asarray(derivative_h2, dtype=np.float64)
        if (
            not selected
            or len(set(selected)) != len(selected)
            or not np.isfinite(normalized_radius_h)
            or normalized_radius_h <= 0.0
            or normalized_radius_h >= self.domain.normalized_radius
            or first.shape != shape
            or second.shape != shape
            or not np.all(np.isfinite(first))
            or not np.all(np.isfinite(second))
            or any(group not in self.group_ids for group in selected)
        ):
            raise ValueError("invalid_input:response_consistency_arrays")
        absolute = np.abs(first - second)
        # A relative derivative comparison is meaningless for a
        # symmetry-protected zero response.  Classify significance by the
        # actual h-step observable effect, then report either relative
        # derivative disagreement (significant) or disagreement divided by a
        # dimensionally matching absolute-effect floor (insignificant).
        # The exact topology/root gates resolve geometry at roughly 1e-10 of
        # the normalized device scale.  Derivative effects below that level
        # are not physically distinguishable from converged root/field noise.
        significance_fraction = RESPONSE_EFFECT_SIGNIFICANCE_FRACTION
        anchor_values = np.asarray(
            list(exact_observables(self.anchor).values()), dtype=np.float64
        )
        characteristic = np.maximum(np.abs(anchor_values), 1.0)[:, None]
        step_by_column = np.asarray(
            [
                normalized_radius_h
                * self.domain.per_group_scale_hat[self.group_ids.index(group)]
                for group in selected
            ],
            dtype=np.float64,
        )[None, :]
        effect = np.maximum(np.abs(first), np.abs(second)) * step_by_column
        floor = significance_fraction * characteristic
        significant = effect > floor
        if self.anchor.diagnostics.up_down_symmetry_enforced and "axis_Z_hat" in names:
            axis_z = names.index("axis_Z_hat")
            if np.any(effect[axis_z, :] > floor[axis_z, :]):
                raise ValueError("failed_validation:symmetry_zero_response")
            significant[axis_z, :] = False
        relative = absolute / np.maximum(np.abs(second), np.finfo(float).tiny)
        insignificant = absolute * step_by_column / floor
        scaled = np.where(significant, relative, insignificant)
        maximum = float(np.max(scaled, initial=0.0))
        if maximum >= MAX_H_H2_SCALED_DIFFERENCE:
            raise ValueError(
                "failed_validation:response_consistency: maximum scaled h/h2 "
                f"difference {maximum:.17g} is not below "
                f"{MAX_H_H2_SCALED_DIFFERENCE:.17g}"
            )
        return readonly(absolute), readonly(scaled), readonly(significant, dtype=bool), significance_fraction

    def _response_failure(
        self, groups: tuple[str, ...], radius: float, error: str
    ) -> ExactResponseTable:
        return ExactResponseTable(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            qualification_status=QUALIFICATION_STATUS,
            domain_certificate_id=self.domain.certificate_id,
            exact_anchor_id=self.anchor.state_id,
            group_ids=groups,
            observable_names=(),
            normalized_radius_h=float(radius),
            normalized_radius_h2=float(radius / 2.0),
            derivative_h_hat_per_current=None,
            derivative_h2_hat_per_current=None,
            h_h2_absolute_difference=None,
            h_h2_scaled_difference=None,
            significant_response_mask=None,
            response_effect_significance_fraction=(
                RESPONSE_EFFECT_SIGNIFICANCE_FRACTION
            ),
            endpoint_state_ids={},
            success=False,
            status=error.split(":", 1)[0],
            warnings=(),
            errors=(error,),
        )
