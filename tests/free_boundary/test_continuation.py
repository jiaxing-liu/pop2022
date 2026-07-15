from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.model import FreeBoundaryFailure
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine


@pytest.mark.slow
def test_small_positive_exact_current_path_converges(
    free_boundary_solver, exact_free_boundary_anchor
):
    preview = FrozenSourcePreviewEngine(anchor_from_forward(free_boundary_solver.forward))
    requested = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    requested[0] += 0.1 * preview.per_group_trust_radii_hat[0]
    result = continue_currents(free_boundary_solver, exact_free_boundary_anchor, requested)
    assert result.success, result.errors
    assert result.completed_progress == 1.0
    assert result.final_state is not None
    assert np.array_equal(result.final_state.currents_hat, requested)
    assert len(result.attempts) >= 8
    assert all(attempt.accepted for attempt in result.attempts)
    assert result.final_state.qualification_status == "experimental_unqualified"
    assert result.final_state.geqdsk_export_allowed is False


def test_rejected_trial_rolls_back_and_halves_without_mutating_anchor(
    monkeypatch, free_boundary_solver, exact_free_boundary_anchor
):
    original = np.array(exact_free_boundary_anchor.psi_plasma_hat, copy=True)
    calls = 0

    def fake_solve(currents, *, initial_state, initial_plasma_hat, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return free_boundary_solver._failure(
                np.asarray(currents),
                "topology_changed:adversarial_trial",
                last_state=initial_state,
                path_progress=kwargs["path_progress"],
                attempted_iterations=3,
            )
        return replace(
            exact_free_boundary_anchor,
            state_id=f"accepted-{calls}",
            anchor_kind="continuation_state",
            parent_state_id=initial_state.state_id,
            currents_hat=np.asarray(currents),
        )

    monkeypatch.setattr(free_boundary_solver, "solve", fake_solve)
    requested = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    requested[0] += 1.0e-7
    result = continue_currents(free_boundary_solver, exact_free_boundary_anchor, requested)
    assert result.success
    assert result.attempts[0].accepted is False
    assert result.attempts[0].step_size == pytest.approx(0.125)
    assert result.attempts[1].accepted is True
    assert result.attempts[1].step_size == pytest.approx(0.0625)
    assert np.array_equal(exact_free_boundary_anchor.psi_plasma_hat, original)


def test_repeated_rejection_returns_underflow_without_final_arrays(
    monkeypatch, free_boundary_solver, exact_free_boundary_anchor
):
    def always_fail(currents, *, initial_state, **kwargs):
        return free_boundary_solver._failure(
            np.asarray(currents),
            "no_separatrix:adversarial",
            last_state=initial_state,
            path_progress=kwargs["path_progress"],
            attempted_iterations=2,
        )

    monkeypatch.setattr(free_boundary_solver, "solve", always_fail)
    requested = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    requested[-1] += 1.0
    result = continue_currents(free_boundary_solver, exact_free_boundary_anchor, requested)
    assert not result.success
    assert result.final_state is None
    assert isinstance(result.failure, FreeBoundaryFailure)
    assert result.failure.status == "continuation_step_underflow"
    assert result.completed_progress == 0.0
    assert not hasattr(result.failure, "psi_total_hat")


def test_invalid_refined_path_step_is_rejected_without_solving(
    free_boundary_solver, exact_free_boundary_anchor
):
    result = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        exact_free_boundary_anchor.currents_hat + 1.0e-8,
        initial_path_step=0.5,
    )
    assert not result.success
    assert result.status == "invalid_input"
    assert result.attempts == ()
