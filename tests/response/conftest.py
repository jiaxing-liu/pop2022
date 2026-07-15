from __future__ import annotations

import pytest

from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine


@pytest.fixture(scope="session")
def symmetric_forward():
    result = solve_forward_equilibrium(
        load_case("reference/inputs/symmetric_baseline.json")
    )
    assert result.success, result.errors
    return result


@pytest.fixture(scope="session")
def symmetric_anchor(symmetric_forward):
    return anchor_from_forward(symmetric_forward)


@pytest.fixture(scope="session")
def symmetric_engine(symmetric_anchor):
    return FrozenSourcePreviewEngine(symmetric_anchor)


@pytest.fixture(scope="session")
def asymmetric_engine():
    result = solve_forward_equilibrium(
        load_case("reference/inputs/asymmetric_baseline.json")
    )
    assert result.success, result.errors
    return FrozenSourcePreviewEngine(anchor_from_forward(result))
