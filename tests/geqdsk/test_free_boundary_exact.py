from __future__ import annotations

import numpy as np
import pytest

from solver.free_boundary.domain import DOMAIN_FORMAT_VERSION, SupportedCurrentDomain
from solver.free_boundary.model import MODEL_ID
from solver.geqdsk.config import load_geqdsk_config
from solver.geqdsk.free_boundary import build_free_boundary_geqdsk


def _qualified_domain(anchor) -> SupportedCurrentDomain:
    return SupportedCurrentDomain(
        format_version=DOMAIN_FORMAT_VERSION,
        model=MODEL_ID,
        status="qualified_local_v1",
        exact_anchor_id=anchor.exact_anchor_id,
        forward_anchor_id=anchor.forward_anchor_id,
        case_id=anchor.case_id,
        group_ids=anchor.group_ids,
        baseline_currents_hat=anchor.currents_hat,
        per_group_scale_hat=np.ones(len(anchor.currents_hat)),
        normalized_radius=0.02,
        qualification_report_sha256="1" * 64,
        qualification_commit="2" * 64,
        exact_geqdsk_qualified=True,
        production_ready=True,
    )


@pytest.mark.slow
def test_exact_free_boundary_geqdsk_uses_state_fields_and_passes_physics(
    exact_free_boundary_anchor,
):
    config = load_geqdsk_config("reference/inputs/geqdsk_physical_scale.json")
    domain = _qualified_domain(exact_free_boundary_anchor)
    build = build_free_boundary_geqdsk(exact_free_boundary_anchor, domain, config)
    assert build.success, build.errors
    assert build.production_ready
    assert build.status == "qualified_exact"
    assert build.data.psirz_wb_per_rad.shape == (config.grid.NH, config.grid.NW)
    assert build.diagnostics.array_axis_order == ("Z", "R")
    assert build.current.current_hat == pytest.approx(
        exact_free_boundary_anchor.plasma_current_hat, rel=2.0e-14
    )
    assert build.current.ampere_relative_error <= config.validation.current_ampere_relative_failure
    assert build.diagnostics.boundary_maximum_relative_flux_error <= (
        config.validation.maximum_boundary_relative_flux_error
    )
    assert build.q_profile.success
    assert np.all(build.data.qpsi > 0.0)
    assert build.data.current_a < 0.0
    expected = config.scale.flux_to_si(
        build.flux_components.psi_plasma_hat + build.flux_components.psi_coils_hat
    )
    assert np.array_equal(build.data.psirz_wb_per_rad, expected)


def test_exact_free_boundary_geqdsk_rejects_candidate_domain(
    exact_free_boundary_anchor,
):
    from solver.free_boundary.domain import candidate_domain

    config = load_geqdsk_config("reference/inputs/geqdsk_physical_scale.json")
    domain = candidate_domain(
        exact_free_boundary_anchor,
        np.ones(len(exact_free_boundary_anchor.currents_hat)),
    )
    with pytest.raises(ValueError, match="qualified export-enabled"):
        build_free_boundary_geqdsk(exact_free_boundary_anchor, domain, config)
