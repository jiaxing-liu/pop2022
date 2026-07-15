from __future__ import annotations

import pytest

from solver.free_boundary.qualification import compute_qualified_anchor_current
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


@pytest.mark.slow
def test_high_elongation_qualified_current_avoids_tangent_cancellation():
    forward = solve_forward_equilibrium(
        load_case("reference/inputs/symmetric_high_elongation.json")
    )
    result = compute_qualified_anchor_current(forward)
    assert result.success, result.errors
    assert result.method_relative_difference <= 1.0e-6
    assert result.final_refinement_relative_change_a <= 1.0e-6
    assert result.final_refinement_relative_change_b <= 1.0e-6
    assert result.resolved_value_hat == pytest.approx(-0.0018209703737, rel=2.0e-9)
