"""Fixed-Ip/fixed-paxis nonlinear free-boundary equilibrium iteration."""

from __future__ import annotations

import hashlib

import numpy as np
from numpy.typing import ArrayLike

from solver.free_boundary.elliptic import DeltaStarOperator
from solver.free_boundary.green_boundary import BoundaryGreenCache
from solver.free_boundary.model import (
    FORMAT_VERSION,
    MODEL_ID,
    AnchorCurrentInvariant,
    BridgeDiagnostics,
    FreeBoundaryDiagnostics,
    FreeBoundaryFailure,
    FreeBoundarySettings,
    FreeBoundaryState,
    NonlinearIteration,
    readonly,
)
from solver.free_boundary.source_quadrature import build_cut_cell_quadrature
from solver.free_boundary.topology import find_equilibrium_topology
from solver.reference.coil_response import unit_response_matrix
from solver.reference.contour_geometry import compare_curves
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.plasma_current import (
    plasma_flux_at_points,
    points_in_polygon,
    trapezoid_weights,
)
from solver.response.anchor import anchor_from_forward


def _state_id(
    forward_anchor_id: str,
    currents_hat: np.ndarray,
    psi_plasma_hat: np.ndarray,
    a_hat: float,
    b_hat: float,
    boundary_points_hat: np.ndarray,
) -> str:
    digest = hashlib.sha256()
    for value in (
        forward_anchor_id.encode("ascii"),
        np.ascontiguousarray(currents_hat, dtype="<f8").tobytes(),
        np.ascontiguousarray(psi_plasma_hat, dtype="<f8").tobytes(),
        np.asarray([a_hat, b_hat], dtype="<f8").tobytes(),
        np.ascontiguousarray(boundary_points_hat, dtype="<f8").tobytes(),
    ):
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()


def _relative_error(value: float, target: float, floor: float = 1.0e-14) -> float:
    return abs(value - target) / max(abs(target), floor)


class FreeBoundarySolver:
    """Prepared exact-model solver sharing one grid/operator/boundary cache."""

    def __init__(
        self,
        forward: ForwardEquilibrium,
        invariant: AnchorCurrentInvariant,
        *,
        settings: FreeBoundarySettings | None = None,
        axis_pressure_target_hat: float = 0.00012338151786210893,
        boundary_pressure_hat: float = 0.0,
        boundary_f_hat: float = 1.0,
    ) -> None:
        if not forward.success or not invariant.success:
            raise ValueError("anchor_invalid:forward_or_invariant_failed")
        self.forward = forward
        self.invariant = invariant
        self.settings = settings or FreeBoundarySettings()
        self.axis_pressure_target_hat = float(axis_pressure_target_hat)
        self.boundary_pressure_hat = float(boundary_pressure_hat)
        self.boundary_f_hat = float(boundary_f_hat)
        physical = (
            self.axis_pressure_target_hat,
            self.boundary_pressure_hat,
            self.boundary_f_hat,
        )
        if not all(np.isfinite(value) for value in physical):
            raise ValueError("invalid_input:profile_targets")
        if self.axis_pressure_target_hat <= self.boundary_pressure_hat:
            raise ValueError("profile_invalid:axis_pressure_must_exceed_boundary")
        if self.boundary_f_hat <= 0.0:
            raise ValueError("profile_invalid:boundary_f_branch")
        self.R_hat = self.settings.R_hat
        self.Z_hat = self.settings.Z_hat
        self.RR_hat, self.ZZ_hat = np.meshgrid(
            self.R_hat, self.Z_hat, indexing="xy"
        )
        self.operator = DeltaStarOperator(self.R_hat, self.Z_hat)
        self.green_cache = BoundaryGreenCache(
            self.R_hat,
            self.Z_hat,
            epsilon_hat2=self.settings.green_epsilon_hat2,
            chunk_size=self.settings.green_chunk_size,
        )
        if not self.green_cache.is_boundary_only:
            raise ValueError("conditioning_failure:green_cache_not_boundary_only")
        response = unit_response_matrix(
            self.RR_hat,
            self.ZZ_hat,
            forward.case.filaments,
            forward.case.current_groups,
        ).reshape(
            self.settings.NZ,
            self.settings.NR,
            len(forward.case.current_groups),
        )
        self.group_response_grid_hat = readonly(response)
        self.group_ids = tuple(group.id for group in forward.case.current_groups)
        self.baseline_currents_hat = readonly(forward.pf_solution.currents_hat)
        self.forward_anchor_id = anchor_from_forward(forward).anchor_id
        self._initial_plasma_hat = readonly(
            plasma_flux_at_points(
                forward.plasma_source,
                self.RR_hat,
                self.ZZ_hat,
                epsilon_hat2=self.settings.green_epsilon_hat2,
                chunk_size=forward.case.integration.chunk_size,
            )
        )
        self._initial_total_hat = readonly(
            self._initial_plasma_hat
            + self._coil_flux(self.baseline_currents_hat)
        )
        symmetry_scale = max(
            float(np.max(np.abs(self._initial_total_hat))),
            np.finfo(float).tiny,
        )
        self.up_down_symmetry_enforced = bool(
            np.allclose(self.Z_hat, -self.Z_hat[::-1], rtol=0.0, atol=2.0e-14)
            and np.max(
                np.abs(self._initial_total_hat - self._initial_total_hat[::-1, :])
            )
            / symmetry_scale
            <= 2.0e-11
        )

    def _coerce_currents(self, value: ArrayLike) -> np.ndarray:
        result = np.asarray(value, dtype=np.float64)
        if result.shape != (len(self.group_ids),) or not np.all(np.isfinite(result)):
            raise ValueError("invalid_input:current_vector")
        return result

    def _failure(
        self,
        currents: np.ndarray,
        error: Exception | str,
        *,
        last_state: FreeBoundaryState | None,
        path_progress: float,
        attempted_iterations: int,
    ) -> FreeBoundaryFailure:
        message = str(error)
        prefix = message.split(":", 1)[0]
        known = {
            "invalid_input",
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
        status = prefix if prefix in known else "nonlinear_not_converged"
        return FreeBoundaryFailure(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            case_id=self.forward.case.case_id,
            group_ids=self.group_ids,
            attempted_currents_hat=readonly(currents),
            path_progress=float(path_progress),
            last_accepted_state_id=None if last_state is None else last_state.state_id,
            attempted_iterations=int(attempted_iterations),
            is_equilibrium=False,
            qualification_status="experimental_unqualified",
            exact_geqdsk_qualified=False,
            geqdsk_export_allowed=False,
            success=False,
            status=status,
            warnings=(),
            errors=(message,),
        )

    def _coil_flux(self, currents: np.ndarray) -> np.ndarray:
        return np.tensordot(self.group_response_grid_hat, currents, axes=(2, 0))

    def _topology(
        self,
        total: np.ndarray,
        *,
        previous: FreeBoundaryState | None,
        axis_seed: tuple[float, float] | None = None,
        x_seeds: tuple[tuple[float, float], ...] | None = None,
    ):
        if previous is not None:
            if axis_seed is None:
                axis_seed = (
                    previous.topology.axis.R_hat,
                    previous.topology.axis.Z_hat,
                )
            if x_seeds is None:
                x_seeds = tuple(
                    (point.R_hat, point.Z_hat)
                    for point in previous.topology.x_points
                )
            expected = previous.topology.axis.classification
        else:
            axis_seed = axis_seed or self.forward.case.problem.magnetic_axis
            x_seeds = x_seeds or self.forward.case.problem.x_points
            expected = "extremum"
        return find_equilibrium_topology(
            self.R_hat,
            self.Z_hat,
            total,
            axis_seed_hat=axis_seed,
            x_point_seeds_hat=x_seeds,
            limiting_x_point_index=self.forward.case.problem.limiting_x_point_index,
            settings=self.settings,
            expected_axis_classification=expected,
        )

    def _source_terms(self, topology):
        span = topology.boundary.flux_span_hat
        if not np.isfinite(span) or span <= 0.0:
            raise ValueError("unsupported_flux_orientation")
        quadrature = build_cut_cell_quadrature(
            self.R_hat,
            self.Z_hat,
            topology.boundary.curve.points_hat,
            order=self.settings.cut_cell_order,
            enforce_up_down_symmetry=self.up_down_symmetry_enforced,
        )
        if quadrature.inverse_R_moment_hat <= 0.0:
            raise ValueError("source_support_mismatch:nonpositive_inverse_R_moment")
        a_hat = (
            self.axis_pressure_target_hat - self.boundary_pressure_hat
        ) / span
        b_hat = (
            -self.invariant.resolved_value_hat
            - a_hat * quadrature.R_moment_hat3
        ) / quadrature.inverse_R_moment_hat
        values = (a_hat, b_hat)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("nonfinite_state:source_coefficients")
        axis_f_squared = self.boundary_f_hat**2 + 2.0 * b_hat * span
        if axis_f_squared <= 0.0:
            raise ValueError("profile_invalid:negative_F_squared")
        weighted_current = (
            -a_hat * quadrature.R_moment_weights_hat3
            - b_hat * quadrature.inverse_R_moment_weights_hat
        )
        source = (a_hat * self.RR_hat**2 + b_hat) * quadrature.nodal_fraction
        return quadrature, a_hat, b_hat, weighted_current, source

    def solve(
        self,
        currents_hat: ArrayLike,
        *,
        initial_state: FreeBoundaryState | None = None,
        initial_plasma_hat: ArrayLike | None = None,
        anchor_kind: str = "continuation_state",
        path_progress: float = 1.0,
    ) -> FreeBoundaryState | FreeBoundaryFailure:
        iterations = 0
        try:
            currents = self._coerce_currents(currents_hat)
        except Exception as error:
            return self._failure(
                np.full(len(self.group_ids), np.nan),
                error,
                last_state=initial_state,
                path_progress=path_progress,
                attempted_iterations=0,
            )
        try:
            if initial_plasma_hat is not None:
                if initial_state is None:
                    raise ValueError(
                        "invalid_input:predicted_plasma_requires_parent_state"
                    )
                predicted = np.asarray(initial_plasma_hat, dtype=np.float64)
                if predicted.shape != self.operator.shape or not np.all(
                    np.isfinite(predicted)
                ):
                    raise ValueError("invalid_input:predicted_plasma")
                plasma = np.array(predicted, copy=True)
            elif initial_state is not None:
                if initial_state.model != MODEL_ID or initial_state.R_hat.shape != self.R_hat.shape:
                    raise ValueError("invalid_input:initial_state")
                plasma = np.array(initial_state.psi_plasma_hat, copy=True)
            else:
                plasma = np.array(self._initial_plasma_hat, copy=True)
            coil = self._coil_flux(currents)
            if not np.all(np.isfinite(coil)):
                raise ValueError("nonfinite_state:coil_flux")
            history: list[NonlinearIteration] = []
            plasma_history: list[np.ndarray] = []
            residual_history: list[np.ndarray] = []
            pending_fallback: np.ndarray | None = None
            pending_residual: float | None = None
            axis_seed = None
            x_seeds = None
            final_linear = None
            for iteration in range(self.settings.maximum_nonlinear_iterations):
                iterations = iteration + 1
                total = plasma + coil
                topology = self._topology(
                    total,
                    previous=initial_state,
                    axis_seed=axis_seed,
                    x_seeds=x_seeds,
                )
                axis_seed = (topology.axis.R_hat, topology.axis.Z_hat)
                x_seeds = tuple(
                    (point.R_hat, point.Z_hat) for point in topology.x_points
                )
                quadrature, a_hat, b_hat, weighted_current, source = self._source_terms(
                    topology
                )
                boundary_cached = self.green_cache.evaluate(weighted_current)
                boundary_full = np.zeros_like(plasma)
                boundary_full.ravel()[self.green_cache.boundary_flat_indices] = boundary_cached
                mapped, final_linear = self.operator.solve(
                    source,
                    boundary_full,
                    residual_failure=1.0e-10,
                )
                residual = mapped - plasma
                relative_update = float(
                    np.max(np.abs(residual)) / topology.boundary.flux_span_hat
                )
                limiting = topology.x_points[topology.limiting_x_point_index]
                if (
                    pending_fallback is not None
                    and pending_residual is not None
                    and relative_update
                    > self.settings.anderson_residual_growth_limit
                    * pending_residual
                ):
                    history.append(
                        NonlinearIteration(
                            iteration=iteration,
                            fixed_point_relative_update=relative_update,
                            damping=self.settings.initial_damping,
                            psi_axis_hat=topology.axis.psi_hat,
                            psi_boundary_hat=topology.boundary.psi_boundary_hat,
                            flux_span_hat=topology.boundary.flux_span_hat,
                            a_hat=a_hat,
                            b_hat=b_hat,
                            plasma_current_hat=float(np.sum(weighted_current)),
                            axis_R_hat=topology.axis.R_hat,
                            axis_Z_hat=topology.axis.Z_hat,
                            limiting_x_R_hat=limiting.R_hat,
                            limiting_x_Z_hat=limiting.Z_hat,
                            update_method="anderson_rejected_residual_growth",
                            accelerated_candidate_accepted=False,
                            anderson_history_size=len(residual_history),
                        )
                    )
                    plasma = pending_fallback
                    pending_fallback = None
                    pending_residual = None
                    plasma_history.clear()
                    residual_history.clear()
                    continue
                pending_fallback = None
                pending_residual = None
                if relative_update <= self.settings.nonlinear_relative_flux_failure:
                    plasma = np.array(mapped, copy=True)
                    history.append(
                        NonlinearIteration(
                            iteration=iteration,
                            fixed_point_relative_update=relative_update,
                            damping=1.0,
                            psi_axis_hat=topology.axis.psi_hat,
                            psi_boundary_hat=topology.boundary.psi_boundary_hat,
                            flux_span_hat=topology.boundary.flux_span_hat,
                            a_hat=a_hat,
                            b_hat=b_hat,
                            plasma_current_hat=float(np.sum(weighted_current)),
                            axis_R_hat=topology.axis.R_hat,
                            axis_Z_hat=topology.axis.Z_hat,
                            limiting_x_R_hat=limiting.R_hat,
                            limiting_x_Z_hat=limiting.Z_hat,
                            update_method="fixed_point_validation_candidate",
                            accelerated_candidate_accepted=False,
                            anderson_history_size=len(residual_history),
                        )
                    )
                    try:
                        return self._validate_state(
                            currents,
                            plasma,
                            coil,
                            initial_state=initial_state,
                            anchor_kind=anchor_kind,
                            history=tuple(history),
                            final_linear_relative_residual=final_linear.relative_residual,
                        )
                    except ValueError as validation_error:
                        prefix = str(validation_error).split(":", 1)[0]
                        if prefix not in {
                            "nonlinear_not_converged",
                            "pde_residual_failed",
                            "green_boundary_failed",
                            "boundary_cache_failed",
                        }:
                            raise
                        plasma_history.clear()
                        residual_history.clear()
                        continue
                plasma_history.append(np.array(plasma, copy=True))
                residual_history.append(np.array(residual, copy=True))
                keep = self.settings.anderson_depth + 1
                plasma_history = plasma_history[-keep:]
                residual_history = residual_history[-keep:]
                fallback = plasma + self.settings.initial_damping * residual
                candidate: np.ndarray | None = None
                update_method = "damped_picard"
                if len(residual_history) >= 3:
                    delta_plasma = np.column_stack(
                        [
                            (plasma_history[index + 1] - plasma_history[index]).ravel()
                            for index in range(len(plasma_history) - 1)
                        ]
                    )
                    delta_residual = np.column_stack(
                        [
                            (residual_history[index + 1] - residual_history[index]).ravel()
                            for index in range(len(residual_history) - 1)
                        ]
                    )
                    try:
                        coefficients = np.linalg.lstsq(
                            delta_residual,
                            residual.ravel(),
                            rcond=self.settings.anderson_rcond,
                        )[0]
                        flat_candidate = (
                            plasma.ravel()
                            + self.settings.anderson_beta * residual.ravel()
                            - (
                                delta_plasma
                                + self.settings.anderson_beta * delta_residual
                            )
                            @ coefficients
                        )
                        proposed = flat_candidate.reshape(plasma.shape)
                        step = float(
                            np.max(np.abs(proposed - plasma))
                            / topology.boundary.flux_span_hat
                        )
                        if (
                            np.all(np.isfinite(proposed))
                            and step
                            <= self.settings.anderson_maximum_step_over_span
                        ):
                            self._topology(
                                proposed + coil,
                                previous=initial_state,
                                axis_seed=axis_seed,
                                x_seeds=x_seeds,
                            )
                            candidate = proposed
                    except (np.linalg.LinAlgError, ValueError):
                        candidate = None
                if candidate is not None:
                    plasma = np.array(candidate, copy=True)
                    pending_fallback = np.array(fallback, copy=True)
                    pending_residual = relative_update
                    update_method = "anderson_type2"
                else:
                    plasma = np.array(fallback, copy=True)
                history.append(
                    NonlinearIteration(
                        iteration=iteration,
                        fixed_point_relative_update=relative_update,
                        damping=(
                            self.settings.anderson_beta
                            if candidate is not None
                            else self.settings.initial_damping
                        ),
                        psi_axis_hat=topology.axis.psi_hat,
                        psi_boundary_hat=topology.boundary.psi_boundary_hat,
                        flux_span_hat=topology.boundary.flux_span_hat,
                        a_hat=a_hat,
                        b_hat=b_hat,
                        plasma_current_hat=float(np.sum(weighted_current)),
                        axis_R_hat=topology.axis.R_hat,
                        axis_Z_hat=topology.axis.Z_hat,
                        limiting_x_R_hat=limiting.R_hat,
                        limiting_x_Z_hat=limiting.Z_hat,
                        update_method=update_method,
                        accelerated_candidate_accepted=candidate is not None,
                        anderson_history_size=len(residual_history),
                    )
                )
            else:
                raise ValueError(
                    "nonlinear_not_converged:maximum_iterations="
                    f"{self.settings.maximum_nonlinear_iterations}"
                )
        except Exception as error:
            return self._failure(
                currents,
                error,
                last_state=initial_state,
                path_progress=path_progress,
                attempted_iterations=iterations,
            )

    def _validate_state(
        self,
        currents: np.ndarray,
        plasma: np.ndarray,
        coil: np.ndarray,
        *,
        initial_state: FreeBoundaryState | None,
        anchor_kind: str,
        history: tuple[NonlinearIteration, ...],
        final_linear_relative_residual: float,
    ) -> FreeBoundaryState:
        total = plasma + coil
        topology = self._topology(total, previous=initial_state)
        quadrature, a_hat, b_hat, weighted_current, source = self._source_terms(topology)
        boundary_cached = self.green_cache.evaluate(weighted_current)
        boundary_full = np.zeros_like(plasma)
        boundary_full.ravel()[self.green_cache.boundary_flat_indices] = boundary_cached
        mapped, linear = self.operator.solve(source, boundary_full, residual_failure=1.0e-10)
        span = topology.boundary.flux_span_hat
        nonlinear_relative = float(np.max(np.abs(mapped - plasma)) / span)
        if nonlinear_relative > self.settings.nonlinear_relative_flux_failure:
            raise ValueError(
                f"nonlinear_not_converged:final_update={nonlinear_relative:.6g}"
            )
        applied = self.operator.apply_interior(plasma)
        pde_residual = np.abs(applied[self.operator.interior_mask] - source[self.operator.interior_mask])
        pde_numerator = float(np.max(pde_residual))
        length = max(
            self.settings.R_max_hat - self.settings.R_min_hat,
            self.settings.Z_max_hat - self.settings.Z_min_hat,
        )
        epsilon_flux = 100.0 * np.finfo(float).eps * max(
            float(np.max(np.abs(plasma))), span, 1.0
        )
        pde_denominator = max(
            float(np.max(np.abs(source[self.operator.interior_mask]))),
            float(np.max(np.abs(plasma))) / length**2,
            epsilon_flux / length**2,
        )
        pde_relative = pde_numerator / pde_denominator
        direct = self.green_cache.evaluate_direct(weighted_current)
        cache_denominator = max(
            span,
            float(np.max(np.abs(boundary_cached))),
            epsilon_flux,
        )
        cache_relative = float(np.max(np.abs(boundary_cached - direct)) / cache_denominator)
        refined = build_cut_cell_quadrature(
            self.R_hat,
            self.Z_hat,
            topology.boundary.curve.points_hat,
            order=self.settings.refined_cut_cell_order,
            enforce_up_down_symmetry=self.up_down_symmetry_enforced,
        )
        refined_weighted = (
            -a_hat * refined.R_moment_weights_hat3
            - b_hat * refined.inverse_R_moment_weights_hat
        )
        independent_boundary = self.green_cache.evaluate_direct(refined_weighted)
        solved_boundary = plasma.ravel()[self.green_cache.boundary_flat_indices]
        boundary_numerator = float(
            np.max(np.abs(solved_boundary - independent_boundary))
        )
        boundary_denominator = max(
            span,
            float(np.max(np.abs(solved_boundary))),
            epsilon_flux,
        )
        boundary_relative = boundary_numerator / boundary_denominator
        current = float(np.sum(weighted_current))
        current_absolute = abs(current - self.invariant.resolved_value_hat)
        current_relative = _relative_error(current, self.invariant.resolved_value_hat)
        pressure_axis = self.boundary_pressure_hat + a_hat * span
        pressure_absolute = abs(pressure_axis - self.axis_pressure_target_hat)
        pressure_relative = _relative_error(
            pressure_axis, self.axis_pressure_target_hat
        )
        dR_weights = trapezoid_weights(self.R_hat)
        dZ_weights = trapezoid_weights(self.Z_hat)
        nodal_area = float(
            np.sum(
                quadrature.nodal_fraction
                * np.outer(dZ_weights, dR_weights)
            )
        )
        support_absolute = abs(nodal_area - quadrature.area_hat2)
        support_relative = support_absolute / quadrature.area_hat2
        lcfs_relative = topology.boundary.maximum_flux_error_hat / span
        refined_area_relative = abs(refined.area_hat2 - quadrature.area_hat2) / refined.area_hat2
        refined_current = float(np.sum(refined_weighted))
        refined_current_relative = _relative_error(refined_current, current)
        gates = {
            "nonlinear_not_converged": nonlinear_relative
            <= self.settings.nonlinear_relative_flux_failure,
            "linear_solve_failed": linear.relative_residual <= 1.0e-10,
            "pde_residual_failed": pde_relative
            <= self.settings.pde_relative_residual_failure,
            "green_boundary_failed": boundary_relative
            <= self.settings.green_boundary_relative_failure,
            "boundary_cache_failed": cache_relative
            <= self.settings.boundary_cache_relative_failure,
            "current_constraint_failed": current_relative
            <= self.settings.current_relative_failure,
            "pressure_constraint_failed": pressure_relative
            <= self.settings.pressure_relative_failure,
            "no_separatrix": lcfs_relative
            <= self.settings.lcfs_relative_flux_failure,
            "source_support_mismatch": support_relative
            <= self.settings.source_support_relative_area_failure,
            "domain_contact": topology.boundary.domain_margin_cells
            >= self.settings.minimum_lcfs_margin_cells,
            "profile_invalid": self.boundary_f_hat**2 + 2.0 * b_hat * span > 0.0,
        }
        failures = [name for name, passed in gates.items() if not passed]
        if failures:
            values = {
                "nonlinear_not_converged": nonlinear_relative,
                "linear_solve_failed": linear.relative_residual,
                "pde_residual_failed": pde_relative,
                "green_boundary_failed": boundary_relative,
                "boundary_cache_failed": cache_relative,
                "current_constraint_failed": current_relative,
                "pressure_constraint_failed": pressure_relative,
                "no_separatrix": lcfs_relative,
                "source_support_mismatch": support_relative,
                "domain_contact": topology.boundary.domain_margin_cells,
            }
            raise ValueError(
                f"{failures[0]}:validation_gates={','.join(failures)}:"
                + ":".join(
                    f"{name}={values[name]:.17g}"
                    for name in failures
                    if name in values
                )
            )
        diagnostics = FreeBoundaryDiagnostics(
            nonlinear_iterations=len(history),
            nonlinear_relative_update=nonlinear_relative,
            pde_residual_numerator=pde_numerator,
            pde_residual_denominator=pde_denominator,
            pde_relative_residual=pde_relative,
            green_boundary_residual_numerator=boundary_numerator,
            green_boundary_residual_denominator=boundary_denominator,
            green_boundary_relative_residual=boundary_relative,
            boundary_cache_relative_error=cache_relative,
            current_absolute_error_hat=current_absolute,
            current_relative_error=current_relative,
            pressure_absolute_error_hat=pressure_absolute,
            pressure_relative_error=pressure_relative,
            lcfs_maximum_flux_error_hat=topology.boundary.maximum_flux_error_hat,
            lcfs_relative_flux_error=lcfs_relative,
            source_support_area_mismatch_hat2=support_absolute,
            source_support_relative_area_mismatch=support_relative,
            minimum_lcfs_margin_cells=topology.boundary.domain_margin_cells,
            cut_cell_refinement_relative_area=refined_area_relative,
            cut_cell_refinement_relative_current=refined_current_relative,
            linear_solve_relative_residual=max(
                final_linear_relative_residual, linear.relative_residual
            ),
            up_down_symmetry_enforced=self.up_down_symmetry_enforced,
            anderson_accepted_steps=sum(
                row.accelerated_candidate_accepted for row in history
            ),
            anderson_rejected_steps=sum(
                row.update_method == "anderson_rejected_residual_growth"
                for row in history
            ),
            iteration_history=history,
        )
        state_identifier = _state_id(
            self.forward_anchor_id,
            currents,
            plasma,
            a_hat,
            b_hat,
            topology.boundary.curve.points_hat,
        )
        return FreeBoundaryState(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            state_id=state_identifier,
            anchor_kind=anchor_kind,
            forward_anchor_id=self.forward_anchor_id,
            parent_state_id=None if initial_state is None else initial_state.state_id,
            case_id=self.forward.case.case_id,
            group_ids=self.group_ids,
            currents_hat=readonly(currents),
            R_hat=readonly(self.R_hat),
            Z_hat=readonly(self.Z_hat),
            psi_plasma_hat=readonly(plasma),
            psi_coils_hat=readonly(coil),
            psi_total_hat=readonly(total),
            source_cell_weights_hat2=readonly(quadrature.area_weights_hat2),
            source_nodal_fraction=readonly(quadrature.nodal_fraction),
            source_weighted_current_hat=readonly(weighted_current),
            a_hat=a_hat,
            b_hat=b_hat,
            plasma_current_target_hat=self.invariant.resolved_value_hat,
            plasma_current_hat=current,
            axis_pressure_target_hat=self.axis_pressure_target_hat,
            boundary_pressure_hat=self.boundary_pressure_hat,
            boundary_f_hat=self.boundary_f_hat,
            presentation_gauge_offset_hat=topology.axis.psi_hat,
            topology=topology,
            diagnostics=diagnostics,
            is_equilibrium=True,
            qualification_status="experimental_unqualified",
            exact_geqdsk_qualified=False,
            geqdsk_export_allowed=False,
            success=True,
            status="converged",
            warnings=(
                "M5 equilibrium is experimental_unqualified until M6",
            ),
            errors=(),
        )

    def solve_anchor(self) -> FreeBoundaryState | FreeBoundaryFailure:
        return self.solve(
            self.baseline_currents_hat,
            anchor_kind="free_boundary_anchor",
            path_progress=0.0,
        )


def compare_anchor_bridge(
    solver: FreeBoundarySolver, state: FreeBoundaryState
) -> BridgeDiagnostics:
    if state.anchor_kind != "free_boundary_anchor" or not state.success:
        raise ValueError("bridge requires a successful free_boundary_anchor")
    forward_topology = solver._topology(solver._initial_total_hat, previous=None)
    exact_topology = state.topology
    axis_displacement = float(
        np.hypot(
            exact_topology.axis.R_hat - forward_topology.axis.R_hat,
            exact_topology.axis.Z_hat - forward_topology.axis.Z_hat,
        )
    )
    exact_x = exact_topology.x_points[exact_topology.limiting_x_point_index]
    forward_x = forward_topology.x_points[forward_topology.limiting_x_point_index]
    x_displacement = float(
        np.hypot(exact_x.R_hat - forward_x.R_hat, exact_x.Z_hat - forward_x.Z_hat)
    )
    curve_comparison = compare_curves(
        exact_topology.boundary.curve,
        forward_topology.boundary.curve,
        sample_count=720,
    )
    forward_span = forward_topology.boundary.flux_span_hat
    exact_aligned = state.psi_total_hat - exact_topology.axis.psi_hat
    forward_aligned = solver._initial_total_hat - forward_topology.axis.psi_hat
    core = points_in_polygon(
        solver.RR_hat,
        solver.ZZ_hat,
        exact_topology.boundary.curve.points_hat,
    ) & points_in_polygon(
        solver.RR_hat,
        solver.ZZ_hat,
        forward_topology.boundary.curve.points_hat,
    )
    if not np.any(core):
        raise ValueError("source_support_mismatch:empty_bridge_core")
    core_difference = float(
        np.max(np.abs(exact_aligned[core] - forward_aligned[core])) / forward_span
    )
    a_change = _relative_error(state.a_hat, solver.forward.case.problem.a_hat)
    b_change = _relative_error(state.b_hat, solver.forward.case.problem.b_hat)
    gates = {
        "axis": axis_displacement <= 2.0e-3,
        "limiting_saddle": x_displacement <= 2.0e-3,
        "lcfs_distance": curve_comparison.maximum_bidirectional_distance_hat <= 3.0e-3,
        "lcfs_area": curve_comparison.relative_area_difference <= 1.0e-2,
        "core_field": core_difference <= 1.0e-2,
        "a": a_change <= 2.0e-2,
        "b": b_change <= 2.0e-2,
    }
    errors = tuple(name for name, passed in gates.items() if not passed)
    return BridgeDiagnostics(
        forward_anchor_id=solver.forward_anchor_id,
        free_boundary_anchor_id=state.state_id,
        axis_displacement_hat=axis_displacement,
        limiting_saddle_displacement_hat=x_displacement,
        lcfs_bidirectional_distance_hat=curve_comparison.maximum_bidirectional_distance_hat,
        lcfs_relative_area_difference=curve_comparison.relative_area_difference,
        core_field_difference_over_forward_span=core_difference,
        a_relative_change=a_change,
        b_relative_change=b_change,
        success=not errors,
        status="success" if not errors else "bridge_failed",
        errors=errors,
    )
