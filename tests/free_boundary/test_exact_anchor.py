from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.model import FreeBoundaryFailure, FreeBoundaryState
from solver.reference.plasma_current import plasma_flux_at_points


def test_exact_anchor_passes_every_frozen_residual_and_truth_gate(
    free_boundary_solver, exact_free_boundary_anchor, exact_anchor_bridge
):
    state = exact_free_boundary_anchor
    diagnostics = state.diagnostics
    settings = free_boundary_solver.settings
    assert isinstance(state, FreeBoundaryState)
    assert state.is_equilibrium is True
    assert state.qualification_status == "experimental_unqualified"
    assert state.exact_geqdsk_qualified is False
    assert state.geqdsk_export_allowed is False
    assert diagnostics.nonlinear_relative_update <= settings.nonlinear_relative_flux_failure
    assert diagnostics.pde_relative_residual <= settings.pde_relative_residual_failure
    assert diagnostics.green_boundary_relative_residual <= settings.green_boundary_relative_failure
    assert diagnostics.boundary_cache_relative_error <= settings.boundary_cache_relative_failure
    assert diagnostics.current_relative_error <= settings.current_relative_failure
    assert diagnostics.pressure_relative_error <= settings.pressure_relative_failure
    assert diagnostics.lcfs_relative_flux_error <= settings.lcfs_relative_flux_failure
    assert diagnostics.source_support_relative_area_mismatch <= settings.source_support_relative_area_failure
    assert diagnostics.minimum_lcfs_margin_cells >= settings.minimum_lcfs_margin_cells
    assert diagnostics.up_down_symmetry_enforced is True
    assert diagnostics.anderson_accepted_steps > 0
    assert state.a_hat == pytest.approx(1.2, rel=2.0e-2)
    assert state.b_hat == pytest.approx(-1.0, rel=2.0e-2)
    assert exact_anchor_bridge.core_field_difference_over_forward_span <= 1.0e-2


def test_initial_field_is_direct_green_evaluation_not_grid_extrapolation(
    free_boundary_solver,
):
    solver = free_boundary_solver
    selected = solver.green_cache.boundary_flat_indices[::53]
    RR = solver.RR_hat.ravel()[selected]
    ZZ = solver.ZZ_hat.ravel()[selected]
    direct = plasma_flux_at_points(
        solver.forward.plasma_source,
        RR,
        ZZ,
        epsilon_hat2=solver.settings.green_epsilon_hat2,
        chunk_size=32,
    )
    assert np.max(np.abs(solver._initial_plasma_hat.ravel()[selected] - direct)) < 2.0e-15


def test_boundary_green_cache_is_boundary_only_and_matches_direct(
    free_boundary_solver, exact_free_boundary_anchor
):
    solver = free_boundary_solver
    state = exact_free_boundary_anchor
    assert solver.green_cache.is_boundary_only
    dense_rows = len(solver.R_hat) * len(solver.Z_hat)
    assert solver.green_cache.response_hat_per_current.shape[0] < dense_rows / 20
    selected = np.arange(0, len(solver.green_cache.boundary_R_hat), 37)
    cached = solver.green_cache.evaluate(state.source_weighted_current_hat)[selected]
    direct = solver.green_cache.evaluate_direct(
        state.source_weighted_current_hat,
        selected_boundary_indices=selected,
    )
    assert np.max(np.abs(cached - direct)) < 2.0e-19


def test_zero_path_is_exact_anchor_identity(free_boundary_solver, exact_free_boundary_anchor):
    result = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        exact_free_boundary_anchor.currents_hat,
    )
    assert result.success
    assert result.completed_progress == 1.0
    assert result.attempts == ()
    assert result.final_state is exact_free_boundary_anchor
    assert result.final_state.state_id == result.anchor_id


def test_anchor_accepts_a_same_mesh_warm_start_with_own_content_identity(
    free_boundary_solver, exact_free_boundary_anchor
):
    """Mesh-refinement qualification may seed the immutable anchor solve.

    A warm start changes convergence only.  It must not turn the anchor into a
    continuation request or change its content identity.
    """

    result = free_boundary_solver.solve_anchor(
        initial_plasma_hat=exact_free_boundary_anchor.psi_plasma_hat
    )
    assert isinstance(result, FreeBoundaryState)
    assert result.success
    assert result.anchor_kind == "free_boundary_anchor"
    # Content IDs include the final floating-point arrays.  A warm start is a
    # valid alternate numerical route, so it must identify itself as its own
    # exact anchor rather than impersonating the byte-frozen cold route.
    assert result.exact_anchor_id == result.state_id
    assert result.forward_anchor_id == exact_free_boundary_anchor.forward_anchor_id


def test_failure_never_carries_stale_equilibrium_arrays(
    free_boundary_solver, exact_free_boundary_anchor
):
    result = free_boundary_solver.solve(
        np.full(len(exact_free_boundary_anchor.group_ids), np.nan),
        initial_state=exact_free_boundary_anchor,
    )
    assert isinstance(result, FreeBoundaryFailure)
    assert result.success is False
    assert result.is_equilibrium is False
    assert not hasattr(result, "psi_total_hat")
    assert result.last_accepted_state_id == exact_free_boundary_anchor.state_id
    with pytest.raises(ValueError, match="GEQDSK permission"):
        replace(exact_free_boundary_anchor, exact_geqdsk_qualified=True)
