from __future__ import annotations

import numpy as np
import pytest

from solver.free_boundary.qualified_response import (
    MAX_H_H2_SCALED_DIFFERENCE,
    RESPONSE_EFFECT_SIGNIFICANCE_FRACTION,
    ExactResponseTable,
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

    boundary = engine.centered_response(
        (engine.group_ids[0],),
        normalized_radius_h=engine.domain.normalized_radius,
    )
    assert boundary.success is False
    assert boundary.status == "invalid_input"


def test_response_consistency_uses_effect_units_and_enforces_symmetry_zero(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    group = engine.group_ids[0]
    names = tuple(exact_observables(engine.anchor))
    shape = (len(names), 1)
    first = np.zeros(shape, dtype=np.float64)
    second = np.zeros(shape, dtype=np.float64)
    step = (
        0.01
        * engine.domain.per_group_scale_hat[engine.group_ids.index(group)]
    )
    axis_r = names.index("axis_R_hat")
    axis_z = names.index("axis_Z_hat")
    first[axis_r, 0] = 1.54 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    second[axis_r, 0] = 1.5 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    first[axis_z, 0] = 0.25 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    second[axis_z, 0] = 0.20 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step

    absolute, scaled, significant, fraction = engine.classify_response_consistency(
        (group,),
        normalized_radius_h=0.01,
        derivative_h=first,
        derivative_h2=second,
    )
    assert fraction == RESPONSE_EFFECT_SIGNIFICANCE_FRACTION
    assert significant[axis_r, 0]
    assert not significant[axis_z, 0]
    assert scaled[axis_r, 0] == pytest.approx(
        absolute[axis_r, 0] / abs(second[axis_r, 0])
    )

    first[axis_z, 0] = 2.0 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    with pytest.raises(ValueError, match="symmetry_zero_response"):
        engine.classify_response_consistency(
            (group,),
            normalized_radius_h=0.01,
            derivative_h=first,
            derivative_h2=second,
        )

    first[axis_z, 0] = 0.0
    first[axis_r, 0] = 2.0 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    second[axis_r, 0] = 1.0 * RESPONSE_EFFECT_SIGNIFICANCE_FRACTION / step
    with pytest.raises(ValueError, match="response_consistency"):
        engine.classify_response_consistency(
            (group,),
            normalized_radius_h=0.01,
            derivative_h=first,
            derivative_h2=second,
        )


def test_exact_response_table_rejects_forged_success_metadata(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    names = tuple(exact_observables(engine.anchor))
    shape = (len(names), 1)
    matrices = []
    for _ in range(4):
        value = np.zeros(shape, dtype=np.float64)
        value.setflags(write=False)
        matrices.append(value)
    mask = np.zeros(shape, dtype=bool)
    mask.setflags(write=False)
    with pytest.raises(ValueError, match="metadata"):
        ExactResponseTable(
            format_version="1.0.0",
            model=engine.anchor.model,
            qualification_status="qualified_local_v1",
            domain_certificate_id=engine.domain.certificate_id,
            exact_anchor_id=engine.anchor.state_id,
            group_ids=(engine.group_ids[0],),
            observable_names=names,
            normalized_radius_h=0.01,
            normalized_radius_h2=0.005,
            derivative_h_hat_per_current=matrices[0],
            derivative_h2_hat_per_current=matrices[1],
            h_h2_absolute_difference=matrices[2],
            h_h2_scaled_difference=matrices[3],
            significant_response_mask=mask,
            response_effect_significance_fraction=RESPONSE_EFFECT_SIGNIFICANCE_FRACTION,
            endpoint_state_ids={
                engine.group_ids[0]: ("a" * 64, "b" * 64, "c" * 64, "d" * 64)
            },
            success=True,
            status="bogus-success",
            warnings=(),
            errors=(),
        )

    assert MAX_H_H2_SCALED_DIFFERENCE == 0.05
