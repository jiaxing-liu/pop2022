from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.reference.contour_geometry import point_in_polygon
from solver.response.model import PreviewSettings
from solver.response.preview import FrozenSourcePreviewEngine, _boundary_geometry


def test_tracked_topology_and_axis_connected_boundary(symmetric_engine):
    result = symmetric_engine.anchor_preview
    assert result.success
    assert result.axis.classification in {"minimum", "maximum"}
    assert all(point.classification == "saddle" for point in result.x_points)
    assert result.diagnostics.candidate_count >= 3
    assert result.diagnostics.saddle_candidate_count >= 2
    assert point_in_polygon(
        (result.axis.R_hat, result.axis.Z_hat), result.boundary.curve.points_hat
    )
    assert result.boundary.flux_span_hat > 0.0
    assert result.boundary.maximum_flux_error_hat < 2.0e-10
    assert result.boundary.domain_margin_cells >= 2.0
    for point in result.x_points:
        distance = np.min(
            np.linalg.norm(
                result.boundary.curve.points_hat
                - np.array([point.R_hat, point.Z_hat]),
                axis=1,
            )
        )
        assert distance < 2.0e-8


def test_implicit_derivatives_match_adaptive_central_difference(symmetric_engine):
    jacobian = symmetric_engine.response_jacobian()
    assert jacobian.success, jacobian.errors
    assert jacobian.maximum_analytic_scaled_difference < 1.0
    assert jacobian.maximum_finite_difference_scaled_error < 1.0
    assert np.all(np.isfinite(jacobian.finite_difference_hat_per_current))
    assert not jacobian.analytic_mask[
        jacobian.observable_names.index("area_hat2")
    ]
    assert not jacobian.analytic_mask[
        jacobian.observable_names.index("perimeter_hat")
    ]
    # In this double-null anchor the vertical extrema coincide with the tracked
    # X points; their response must therefore follow those saddle branches.
    for extreme, saddle in (("top", "x0"), ("bottom", "x1")):
        for coordinate in ("R_hat", "Z_hat"):
            extreme_row = jacobian.observable_names.index(f"{extreme}_{coordinate}")
            saddle_row = jacobian.observable_names.index(f"{saddle}_{coordinate}")
            assert np.allclose(
                jacobian.implicit_hat_per_current[extreme_row],
                jacobian.implicit_hat_per_current[saddle_row],
                rtol=2e-12,
                atol=2e-12,
            )


def test_pair_symmetry_and_independent_coil_asymmetric_vertical_response(
    symmetric_engine, asymmetric_engine
):
    symmetric = symmetric_engine.response_jacobian()
    axis_z = symmetric.observable_names.index("axis_Z_hat")
    assert np.max(np.abs(symmetric.implicit_hat_per_current[axis_z])) < 2.0e-8
    asymmetric = asymmetric_engine.response_jacobian()
    assert asymmetric.success, asymmetric.errors
    axis_z = asymmetric.observable_names.index("axis_Z_hat")
    assert np.max(np.abs(asymmetric.implicit_hat_per_current[axis_z])) > 1.0e-2


def test_trust_region_suppresses_linear_prediction_but_keeps_frozen_field(
    symmetric_engine,
):
    delta = np.zeros(len(symmetric_engine.group_ids))
    delta[0] = 1.01 * symmetric_engine.per_group_trust_radii_hat[0]
    result = symmetric_engine.evaluate(delta)
    assert result.success
    assert result.status == "success_with_warnings"
    assert result.diagnostics.within_linear_trust_region is False
    assert symmetric_engine.linear_observable_prediction(delta) is None
    assert any("outside" in warning for warning in result.warnings)


def test_combined_trust_gate_enforces_actual_forcing(symmetric_engine):
    delta = symmetric_engine.per_group_trust_radii_hat / np.sqrt(
        len(symmetric_engine.group_ids)
    )
    result = symmetric_engine.evaluate(delta)
    assert result.success
    assert result.diagnostics.ellipsoidal_trust_norm <= 1.0 + 1.0e-12
    assert result.diagnostics.forcing_trust_norm > 1.0
    assert result.diagnostics.normalized_trust_norm == max(
        result.diagnostics.ellipsoidal_trust_norm,
        result.diagnostics.forcing_trust_norm,
        result.diagnostics.displacement_trust_norm,
    )
    assert result.diagnostics.within_linear_trust_region is False
    assert symmetric_engine.linear_observable_prediction(delta) is None


def test_linear_prediction_uses_converged_fd_rows_for_area_and_perimeter(
    symmetric_engine,
):
    jacobian = symmetric_engine.response_jacobian()
    delta = 0.05 * symmetric_engine.per_group_trust_radii_hat / np.sqrt(
        len(symmetric_engine.group_ids)
    )
    prediction = symmetric_engine.linear_observable_prediction(delta)
    assert prediction is not None
    base = symmetric_engine.anchor_preview.observables
    for name in ("area_hat2", "perimeter_hat"):
        row = jacobian.observable_names.index(name)
        expected = base[name] + float(
            jacobian.finite_difference_hat_per_current[row] @ delta
        )
        assert prediction[name] == pytest.approx(expected, rel=1.0e-14, abs=1.0e-15)
        assert prediction[name] != base[name]


def test_competing_lower_saddle_is_a_named_limiting_branch_failure(
    symmetric_engine,
):
    state = symmetric_engine._anchor_state
    limiting = state.x_points[symmetric_engine.anchor.limiting_x_point_index]
    outer = max(state.all_candidates, key=lambda point: point.psi_hat)
    assert outer.classification == "saddle"
    lower = replace(
        outer,
        psi_hat=state.axis.psi_hat
        + 0.5 * (limiting.psi_hat - state.axis.psi_hat),
    )
    candidates = tuple(
        lower if point.id == outer.id else point for point in state.all_candidates
    )
    with pytest.raises(ValueError, match="limiting_branch_changed"):
        _boundary_geometry(
            state.field,
            state.axis,
            state.x_points,
            candidates,
            symmetric_engine.anchor.limiting_x_point_index,
            symmetric_engine.settings,
        )


def test_nonfinite_and_topology_failures_never_return_stale_payload(symmetric_engine):
    invalid = symmetric_engine.evaluate([np.nan] * len(symmetric_engine.group_ids))
    assert not invalid.success
    assert invalid.status == "invalid_input"
    assert invalid.psi_preview_hat is None
    assert invalid.boundary is None
    assert invalid.axis is None
    extreme = np.zeros(len(symmetric_engine.group_ids))
    extreme[-1] = 1000.0 * symmetric_engine.per_group_trust_radii_hat[-1]
    failed = symmetric_engine.evaluate(extreme)
    assert not failed.success
    assert failed.status in {
        "critical_root_failed",
        "ambiguous_critical_assignment",
        "no_separatrix_proxy",
        "no_closed_core",
        "domain_contact",
        "conditioning_failure",
        "unsupported_flux_orientation",
    }
    assert failed.psi_preview_hat is None and failed.boundary is None


def test_domain_and_conditioning_gates_reject_anchor_geometry(symmetric_anchor):
    with pytest.raises(ValueError, match="domain_contact"):
        FrozenSourcePreviewEngine(
            symmetric_anchor, PreviewSettings(minimum_domain_margin_cells=100.0)
        )


def test_over_tight_fd_tolerance_fails_independent_convergence_gate(
    symmetric_anchor,
):
    engine = FrozenSourcePreviewEngine(
        symmetric_anchor,
        PreviewSettings(
            implicit_fd_relative_tolerance=1.0e-14,
            implicit_fd_absolute_tolerance=1.0e-14,
            finite_difference_max_refinements=2,
        ),
    )
    jacobian = engine.response_jacobian()
    assert not jacobian.success
    assert any("finite-difference convergence" in error for error in jacobian.errors)
    with pytest.raises(ValueError, match="conditioning_failure"):
        FrozenSourcePreviewEngine(
            symmetric_anchor,
            PreviewSettings(
                hessian_condition_warning=1.01,
                hessian_condition_failure=1.1,
            ),
        )
