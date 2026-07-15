from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.response.exact_anchor import exact_preview_anchor
from solver.response.qualified_comparison import compare_exact_and_preview
from solver.response.preview import FrozenSourcePreviewEngine
from solver.free_boundary.qualified_response import QualifiedResponseEngine


DOMAIN = "reference/expected_outputs/supported_current_domain.json"


def test_exact_preview_anchor_is_content_bound_and_preview_remains_non_equilibrium(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    anchor = exact_preview_anchor(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    assert anchor.anchor_kind == "free_boundary_exact_anchor"
    assert anchor.exact_state_id == exact_free_boundary_anchor.state_id
    assert anchor.anchor_id != anchor.exact_state_id
    preview = FrozenSourcePreviewEngine(anchor).evaluate(
        np.zeros(len(anchor.current_groups))
    )
    assert preview.success
    assert preview.anchor_id == anchor.anchor_id
    assert preview.anchor_kind == "free_boundary_exact_anchor"
    assert preview.is_equilibrium is False
    assert preview.geqdsk_export_allowed is False
    np.testing.assert_allclose(
        preview.psi_preview_hat,
        exact_free_boundary_anchor.psi_total_hat,
        rtol=0.0,
        atol=5.0e-14,
    )
    assert preview.diagnostics is not None
    assert preview.diagnostics.plasma_unchanged is True

    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, input_sha256="0" * 64)

    changed_currents = np.array(anchor.baseline_currents_hat, copy=True)
    changed_currents[0] += 1.0e-6
    changed_currents.setflags(write=False)
    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, baseline_currents_hat=changed_currents)

    changed_boundary = np.array(anchor.source_lcfs_points_hat, copy=True)
    changed_boundary[0, 0] += 1.0e-8
    changed_boundary.setflags(write=False)
    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, source_lcfs_points_hat=changed_boundary)

    with pytest.raises(ValueError, match="content identifier"):
        replace(anchor, domain_certificate_id="0" * 64)


def test_exact_preview_comparison_binds_identical_currents_and_truth_flags(
    free_boundary_solver,
    exact_free_boundary_anchor,
) -> None:
    exact_engine = QualifiedResponseEngine(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    exact = exact_engine.solve(np.zeros(len(exact_engine.group_ids)))
    anchor = exact_preview_anchor(
        free_boundary_solver, exact_free_boundary_anchor, DOMAIN
    )
    preview = FrozenSourcePreviewEngine(anchor).evaluate(
        np.zeros(len(anchor.current_groups))
    )
    comparison = compare_exact_and_preview(exact, preview)
    assert comparison.success
    assert comparison.preview_model == "frozen_source_preview"
    assert comparison.preview_is_equilibrium is False
    assert comparison.preview_geqdsk_export_allowed is False
    assert comparison.exact_state_id == exact_free_boundary_anchor.state_id
    for name in comparison.observable_names:
        assert comparison.model_form_difference[name] == (
            comparison.preview_observables[name]
            - comparison.exact_observables[name]
        )

    altered = np.array(preview.currents_hat, copy=True)
    altered[0] += 1.0e-6
    altered.setflags(write=False)
    with pytest.raises(ValueError, match="current_mismatch"):
        compare_exact_and_preview(exact, replace(preview, currents_hat=altered))
