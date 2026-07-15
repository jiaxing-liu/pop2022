"""Rollback-safe PF-current continuation for experimental M5 equilibria."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from solver.free_boundary.domain import SupportedCurrentDomain
from solver.free_boundary.model import (
    FORMAT_VERSION,
    MODEL_ID,
    ContinuationAttempt,
    ContinuationResult,
    FreeBoundaryFailure,
    FreeBoundaryState,
    readonly,
)
from solver.free_boundary.nonlinear import FreeBoundarySolver


def _result(
    anchor: FreeBoundaryState,
    requested: np.ndarray,
    *,
    final_state: FreeBoundaryState | None,
    failure: FreeBoundaryFailure | None,
    attempts: list[ContinuationAttempt],
    progress: float,
) -> ContinuationResult:
    success = final_state is not None
    errors = () if failure is None else failure.errors
    return ContinuationResult(
        format_version=FORMAT_VERSION,
        model=MODEL_ID,
        anchor_id=anchor.state_id,
        requested_currents_hat=readonly(requested),
        final_state=final_state,
        failure=failure,
        attempts=tuple(attempts),
        completed_progress=float(progress),
        is_equilibrium=success,
        qualification_status="experimental_unqualified",
        exact_geqdsk_qualified=False,
        geqdsk_export_allowed=False,
        success=success,
        status="converged" if success else failure.status,
        warnings=("M5 continuation is experimental_unqualified until M6",),
        errors=errors,
    )


def continue_currents(
    solver: FreeBoundarySolver,
    anchor: FreeBoundaryState,
    requested_currents_hat: ArrayLike,
    *,
    starting_state: FreeBoundaryState | None = None,
    initial_path_step: float | None = None,
    maximum_path_step: float | None = None,
    supported_domain: SupportedCurrentDomain | None = None,
) -> ContinuationResult:
    """Trace an absolute-current request with secant prediction and rollback."""

    requested: np.ndarray | None = None
    try:
        requested = solver._coerce_currents(requested_currents_hat)
        start = anchor if starting_state is None else starting_state
        solver._validate_compatible_state(anchor, require_anchor=True)
        solver._validate_compatible_state(start)
        if start.exact_anchor_id != anchor.state_id:
            raise ValueError("invalid_input:continuation_anchor")
        if supported_domain is not None:
            supported_domain.require_state(anchor)
            supported_domain.require_state(start)
            supported_domain.require(requested)
        path_cap = (
            solver.settings.maximum_path_step
            if maximum_path_step is None
            else float(maximum_path_step)
        )
        if (
            not np.isfinite(path_cap)
            or path_cap <= 0.0
            or path_cap > solver.settings.maximum_path_step
        ):
            raise ValueError("invalid_input:maximum_path_step")
        step = (
            path_cap
            if initial_path_step is None
            else float(initial_path_step)
        )
        if (
            not np.isfinite(step)
            or step <= 0.0
            or step > path_cap
        ):
            raise ValueError("invalid_input:initial_path_step")
    except Exception as error:
        attempted = (
            np.full(len(solver.group_ids), np.nan)
            if requested is None
            else requested
        )
        failure = solver._failure(
            attempted,
            error,
            last_state=None,
            path_progress=0.0,
            attempted_iterations=0,
        )
        return _result(
            anchor,
            attempted,
            final_state=None,
            failure=failure,
            attempts=[],
            progress=0.0,
        )

    # Exact identity: a zero path must return the immutable anchor object.
    if np.array_equal(requested, start.currents_hat):
        return _result(
            anchor,
            requested,
            final_state=start,
            failure=None,
            attempts=[],
            progress=1.0,
        )

    direction = requested - start.currents_hat
    accepted_states: list[tuple[float, FreeBoundaryState]] = [(0.0, start)]
    attempts: list[ContinuationAttempt] = []
    progress = 0.0
    step = min(1.0, step)
    while progress < 1.0:
        target = min(1.0, progress + step)
        currents = start.currents_hat + target * direction
        if supported_domain is not None:
            # The ellipsoid is convex, but the explicit per-step check keeps
            # the no-extrapolation contract locally auditable.
            supported_domain.require(currents)
        parent = accepted_states[-1][1]
        predictor = np.array(parent.psi_plasma_hat, copy=True)
        if len(accepted_states) >= 2:
            older_progress, older = accepted_states[-2]
            denominator = progress - older_progress
            if denominator > 0.0:
                predictor += (target - progress) / denominator * (
                    parent.psi_plasma_hat - older.psi_plasma_hat
                )
        solved = solver.solve(
            currents,
            initial_state=parent,
            initial_plasma_hat=predictor,
            anchor_kind="continuation_state",
            path_progress=target,
        )
        if isinstance(solved, FreeBoundaryState):
            attempts.append(
                ContinuationAttempt(
                    target_progress=target,
                    step_size=target - progress,
                    accepted=True,
                    status=solved.status,
                    nonlinear_iterations=solved.diagnostics.nonlinear_iterations,
                    state_id=solved.state_id,
                    errors=(),
                )
            )
            accepted_states.append((target, solved))
            progress = target
            if solved.diagnostics.nonlinear_iterations <= 25 and progress < 1.0:
                step = min(
                    path_cap,
                    step * 1.5,
                    1.0 - progress,
                )
            continue

        attempts.append(
            ContinuationAttempt(
                target_progress=target,
                step_size=target - progress,
                accepted=False,
                status=solved.status,
                nonlinear_iterations=solved.attempted_iterations,
                state_id=None,
                errors=solved.errors,
            )
        )
        step *= 0.5
        if step < solver.settings.minimum_path_step:
            terminal = solver._failure(
                requested,
                "continuation_step_underflow:last_error=" + solved.errors[0],
                last_state=accepted_states[-1][1],
                path_progress=progress,
                attempted_iterations=sum(row.nonlinear_iterations for row in attempts),
            )
            return _result(
                anchor,
                requested,
                final_state=None,
                failure=terminal,
                attempts=attempts,
                progress=progress,
            )

    return _result(
        anchor,
        requested,
        final_state=accepted_states[-1][1],
        failure=None,
        attempts=attempts,
        progress=1.0,
    )
