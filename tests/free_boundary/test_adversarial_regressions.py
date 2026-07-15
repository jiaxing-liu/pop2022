from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

import solver.free_boundary.green_boundary as green_boundary_module
from solver.free_boundary.cli import _profile
from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.green_boundary import (
    BoundaryGreenCache,
    independent_ring_green_carlson,
)
from solver.free_boundary.model import (
    FAILURE_STATUSES,
    FORMAT_VERSION,
    MODEL_ID,
    ContinuationResult,
    free_boundary_state_id,
    readonly,
)
from solver.free_boundary.nonlinear import supports_up_down_symmetry
from solver.free_boundary.output import (
    load_free_boundary_bundle,
    write_free_boundary_outputs,
)
from solver.free_boundary.source_quadrature import (
    boundary_moment_current,
    build_cut_cell_quadrature,
    conservative_nodal_source,
)
from solver.free_boundary.topology import domain_margin_cells
from solver.reference.green_function import ring_green_hat
from solver.reference.plasma_current import trapezoid_weights


def _synthetic_continuation_state(anchor, currents, parent):
    currents = readonly(currents)
    physical_scalars = (
        anchor.a_hat,
        anchor.b_hat,
        anchor.plasma_current_target_hat,
        anchor.plasma_current_hat,
        anchor.axis_pressure_target_hat,
        anchor.boundary_pressure_hat,
        anchor.boundary_f_hat,
        anchor.presentation_gauge_offset_hat,
    )
    identifier = free_boundary_state_id(
        anchor_kind="continuation_state",
        exact_anchor_reference=anchor.exact_anchor_id,
        forward_anchor_id=anchor.forward_anchor_id,
        case_id=anchor.case_id,
        group_ids=anchor.group_ids,
        currents_hat=currents,
        R_hat=anchor.R_hat,
        Z_hat=anchor.Z_hat,
        psi_plasma_hat=anchor.psi_plasma_hat,
        psi_coils_hat=anchor.psi_coils_hat,
        psi_total_hat=anchor.psi_total_hat,
        source_cell_weights_hat2=anchor.source_cell_weights_hat2,
        source_nodal_fraction=anchor.source_nodal_fraction,
        source_weighted_current_hat=anchor.source_weighted_current_hat,
        physical_scalars=physical_scalars,
        boundary_points_hat=anchor.topology.boundary.curve.points_hat,
    )
    return replace(
        anchor,
        state_id=identifier,
        anchor_kind="continuation_state",
        parent_state_id=parent.state_id,
        currents_hat=currents,
    )


def test_conservative_nodal_source_preserves_signed_cell_current():
    R = np.linspace(0.81, 1.19, 37)
    Z = np.linspace(-0.21, 0.17, 43)
    row, column = np.indices((len(Z) - 1, len(R) - 1))
    weighted = 1.0e-8 * (1.0 + 0.2 * row - 0.1 * column)
    source = conservative_nodal_source(R, Z, weighted)
    weights = np.outer(trapezoid_weights(Z), trapezoid_weights(R))
    recovered = float(np.sum(-source / R[None, :] * weights))
    assert recovered == pytest.approx(float(np.sum(weighted)), rel=2.0e-15)


def test_boundary_moment_current_is_independent_of_cut_cell_integration():
    theta = np.linspace(0.0, 2.0 * np.pi, 513, endpoint=False)
    points = np.column_stack((1.0 + 0.09 * np.cos(theta), 0.12 * np.sin(theta)))
    R = np.linspace(0.8, 1.2, 79)
    Z = np.linspace(-0.2, 0.2, 83)
    quadrature = build_cut_cell_quadrature(R, Z, points, order=8)
    a_hat, b_hat = 1.2, -1.0
    cell_current = float(
        np.sum(
            -a_hat * quadrature.R_moment_weights_hat3
            - b_hat * quadrature.inverse_R_moment_weights_hat
        )
    )
    independent = boundary_moment_current(points, a_hat, b_hat)
    assert independent == pytest.approx(cell_current, rel=5.0e-12, abs=2.0e-15)


def test_carlson_boundary_oracle_detects_common_production_kernel_mutation(
    monkeypatch,
):
    R = np.linspace(0.8, 1.2, 9)
    Z = np.linspace(-0.2, 0.2, 11)
    original = green_boundary_module.ring_green_hat
    monkeypatch.setattr(
        green_boundary_module,
        "ring_green_hat",
        lambda *args, **kwargs: 1.25 * original(*args, **kwargs),
    )
    cache = BoundaryGreenCache(R, Z, epsilon_hat2=1.0e-12)
    weighted = np.linspace(0.1, 1.0, (len(R) - 1) * (len(Z) - 1)) * 1.0e-6
    cached = cache.evaluate(weighted)
    primary_direct = cache.evaluate_direct(weighted)
    independent = cache.evaluate_independent(weighted)
    assert np.array_equal(cached, primary_direct)
    assert np.max(np.abs(primary_direct - independent)) / np.max(
        np.abs(independent)
    ) == pytest.approx(0.25, rel=2.0e-12)


@pytest.mark.parametrize(
    "coordinates",
    [
        (1.1, 0.2, 0.8, -0.1),
        (0.82, -0.18, 1.05, 0.0),
        (1.18, 0.18, 0.95, 0.06),
        (1.1, 1000.0, 0.8, 0.0),
    ],
)
def test_carlson_green_matches_qualified_production_at_independent_points(coordinates):
    independent = float(independent_ring_green_carlson(*coordinates))
    production = float(ring_green_hat(*coordinates))
    assert independent == pytest.approx(production, rel=2.0e-8, abs=2.0e-14)


def test_refined_continuation_never_regrows_above_run_cap(
    monkeypatch, free_boundary_solver, exact_free_boundary_anchor
):
    def fake_solve(currents, *, initial_state, **kwargs):
        return _synthetic_continuation_state(
            exact_free_boundary_anchor,
            currents,
            initial_state,
        )

    monkeypatch.setattr(free_boundary_solver, "solve", fake_solve)
    requested = exact_free_boundary_anchor.currents_hat + 1.0e-7
    result = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        requested,
        initial_path_step=1.0 / 16.0,
        maximum_path_step=1.0 / 16.0,
    )
    assert result.success
    assert max(item.step_size for item in result.attempts) <= 1.0 / 16.0
    assert len(result.attempts) == 16


def test_state_bridge_and_completion_identity_mutations_are_rejected(
    free_boundary_solver, exact_free_boundary_anchor
):
    anchor = exact_free_boundary_anchor
    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, axis_pressure_target_hat=2.0 * anchor.axis_pressure_target_hat)
    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, R_hat=readonly(anchor.R_hat + 1.0e-4))
    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, forward_anchor_id="0" * 64)
    with pytest.raises(ValueError, match="complete exactly"):
        ContinuationResult(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            anchor_id=anchor.state_id,
            requested_currents_hat=readonly(anchor.currents_hat + 1.0),
            final_state=anchor,
            failure=None,
            attempts=(),
            completed_progress=0.5,
            is_equilibrium=True,
            qualification_status="experimental_unqualified",
            exact_geqdsk_qualified=False,
            geqdsk_export_allowed=False,
            success=True,
            status="converged",
            warnings=(),
            errors=(),
        )


def test_success_requires_bound_evidence_and_nonfinite_failure_is_serializable(
    tmp_path,
    free_boundary_solver,
    free_boundary_invariant,
    exact_free_boundary_anchor,
    exact_anchor_bridge,
):
    with pytest.raises(ValueError, match="requires invariant and bridge"):
        write_free_boundary_outputs(exact_free_boundary_anchor, tmp_path / "unbridged")
    mismatched_bridge = replace(
        exact_anchor_bridge,
        free_boundary_anchor_id="0" * 64,
    )
    with pytest.raises(ValueError, match="identity mismatch"):
        write_free_boundary_outputs(
            exact_free_boundary_anchor,
            tmp_path / "wrong-bridge",
            invariant=free_boundary_invariant,
            bridge=mismatched_bridge,
        )
    mismatched_invariant = replace(
        free_boundary_invariant,
        resolved_value_hat=2.0 * free_boundary_invariant.resolved_value_hat,
    )
    with pytest.raises(ValueError, match="identity mismatch"):
        write_free_boundary_outputs(
            exact_free_boundary_anchor,
            tmp_path / "wrong-invariant",
            invariant=mismatched_invariant,
            bridge=exact_anchor_bridge,
        )
    invalid = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        np.full(len(exact_free_boundary_anchor.currents_hat), np.nan),
    )
    output = tmp_path / "invalid"
    write_free_boundary_outputs(invalid, output)
    document, arrays = load_free_boundary_bundle(output)
    assert document["success"] is False
    assert document["failure"]["attempted_currents_hat"] == [None] * len(
        exact_free_boundary_anchor.currents_hat
    )
    assert arrays == {}


def test_profile_is_explicit_exact_and_strict():
    valid = {
        "axis_pressure_target_hat": 1.0e-4,
        "boundary_pressure_hat": 0.0,
        "boundary_f_hat": 1.0,
    }
    assert _profile(valid) == valid
    for invalid in (
        None,
        {"axis_pressure_target_hat": 1.0e-4},
        valid | {"hidden": 1.0},
        valid | {"axis_pressure_target_hat": float("nan")},
        valid | {"axis_pressure_target_hat": -1.0},
        valid | {"boundary_f_hat": 0.0},
    ):
        with pytest.raises(ValueError):
            _profile(invalid)


def test_anisotropic_domain_margin_uses_each_axis_spacing():
    R = np.linspace(0.8, 1.2, 41)  # dR=0.01
    Z = np.linspace(-0.1, 0.1, 201)  # dZ=0.001
    points = np.array(
        [
            [0.8395, -0.05],
            [1.1605, -0.05],
            [1.1605, 0.05],
            [0.8395, 0.05],
        ]
    )
    assert domain_margin_cells(R, Z, points) == pytest.approx(3.95)


def test_every_stable_failure_status_remains_machine_distinct(
    free_boundary_solver,
):
    currents = np.array(free_boundary_solver.baseline_currents_hat, copy=True)
    for status in sorted(FAILURE_STATUSES):
        failure = free_boundary_solver._failure(
            currents,
            status + ":adversarial",
            last_state=None,
            path_progress=0.25,
            attempted_iterations=2,
        )
        assert failure.status == status
        assert failure.success is False
        assert not hasattr(failure, "psi_total_hat")


def test_symmetry_requires_plasma_and_every_group_separately():
    Z = np.linspace(-1.0, 1.0, 7)
    odd = Z[:, None] * np.ones((1, 5))
    plasma = odd
    response = np.stack((-odd, np.ones_like(odd)), axis=2)
    assert np.allclose(plasma + response[:, :, 0], 0.0)
    assert not supports_up_down_symmetry(Z, plasma, response)
    even = Z[:, None] ** 2 * np.ones((1, 5))
    even_response = np.stack((even, 2.0 * even), axis=2)
    assert supports_up_down_symmetry(Z, even, even_response)


def test_exact_anchor_gates_actual_and_independent_current(
    exact_free_boundary_anchor,
):
    state = exact_free_boundary_anchor
    diagnostics = state.diagnostics
    assert diagnostics.current_relative_error <= 1.0e-8
    assert diagnostics.boundary_moment_current_relative_error <= 1.0e-8
    assert diagnostics.pde_source_current_hat == pytest.approx(
        state.plasma_current_target_hat, rel=2.0e-15
    )
    assert state.plasma_current_hat == diagnostics.pde_source_current_hat
