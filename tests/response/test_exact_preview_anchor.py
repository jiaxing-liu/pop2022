from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.response.exact_anchor import exact_preview_anchor
from solver.response.preview import FrozenSourcePreviewEngine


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
