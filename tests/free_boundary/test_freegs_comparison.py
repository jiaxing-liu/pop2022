from __future__ import annotations

import sys

import numpy as np
import pytest

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.freegs_comparison import (
    compare_freegs_state,
    run_freegs_static_equilibrium,
)
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine


pytestmark = [pytest.mark.external_freegs, pytest.mark.slow]
if sys.version_info >= (3, 13) or int(np.__version__.split(".", 1)[0]) >= 2:
    pytest.skip(
        "FreeGS 0.8.2 critical-point code requires Python 3.12/NumPy 1.26",
        allow_module_level=True,
    )


def test_freegs_anchor_static_equilibrium_matches_frozen_thresholds(
    exact_free_boundary_anchor,
    free_boundary_forward,
):
    external = run_freegs_static_equilibrium(
        exact_free_boundary_anchor,
        free_boundary_forward.case,
    )
    comparison = compare_freegs_state(exact_free_boundary_anchor, external)
    assert external.success, external.errors
    assert comparison.success, comparison.errors
    assert external.freegs_version == "0.8.2"
    assert external.psi_total_hat.shape == (257, 257)
    assert external.fixed_point_relative_history[-1] <= 5.0e-8
    assert external.unit_green_maximum_absolute_error <= 5.0e-15
    assert external.separatrix_rejected_point_count <= 4
    assert external.separatrix_retained_maximum_relative_flux_error <= 1.0e-3


def test_freegs_nonzero_supported_endpoint_matches_frozen_thresholds(
    exact_free_boundary_anchor,
    free_boundary_forward,
    free_boundary_solver,
):
    preview = FrozenSourcePreviewEngine(anchor_from_forward(free_boundary_forward))
    requested = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    requested[0] += 0.02 * preview.per_group_trust_radii_hat[0]
    continuation = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        requested,
    )
    assert continuation.success, continuation.errors
    assert continuation.final_state is not None
    external = run_freegs_static_equilibrium(
        continuation.final_state,
        free_boundary_forward.case,
    )
    comparison = compare_freegs_state(continuation.final_state, external)
    assert external.success, external.errors
    assert comparison.success, comparison.errors
