from __future__ import annotations

import numpy as np

from solver.free_boundary.qualified_response import (
    QualifiedResponseEngine,
    exact_observables,
)


DOMAIN = "reference/expected_outputs/supported_current_domain.json"


def test_qualified_response_zero_identity_and_observables(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    result = engine.solve(np.zeros(len(engine.group_ids)))
    assert result.success
    assert result.status == "qualified_exact"
    assert result.state is exact_free_boundary_anchor
    assert result.is_equilibrium is True
    assert result.exact_geqdsk_qualified is True
    assert result.geqdsk_export_allowed is True
    assert result.observables == exact_observables(exact_free_boundary_anchor)
    assert result.continuation is not None
    assert result.continuation.attempts == ()


def test_qualified_response_rejects_outside_without_stale_state(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    delta = np.zeros(len(engine.group_ids))
    delta[0] = 1.01 * engine.domain.normalized_radius * engine.domain.per_group_scale_hat[0]
    result = engine.solve(delta)
    assert result.success is False
    assert result.status == "outside_qualified_current_domain"
    assert result.state is None
    assert result.observables == {}
    assert result.is_equilibrium is False
    assert result.exact_geqdsk_qualified is False
    assert result.geqdsk_export_allowed is False


def test_qualified_response_schema_and_response_validation_are_strict(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    bad_mapping = {name: 0.0 for name in engine.group_ids[:-1]}
    failed = engine.solve(bad_mapping)
    assert failed.status == "invalid_input"
    assert failed.requested_currents_hat is None

    table = engine.centered_response((engine.group_ids[0],), normalized_radius_h=0.021)
    assert table.success is False
    assert table.status == "invalid_input"
    assert table.derivative_h_hat_per_current is None
    assert table.endpoint_state_ids == {}
