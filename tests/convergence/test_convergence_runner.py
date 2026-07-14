from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from solver.reference.convergence import run_custom_series
from solver.reference.io import case_from_mapping


ROOT = Path(__file__).resolve().parents[2]


def small_case():
    mapping = json.loads(
        (ROOT / "reference/inputs/symmetric_baseline.json").read_text()
    )
    mapping["geometry"].update(
        matching_point_count=28,
        canonical_curve_points=128,
        ray_count=90,
    )
    mapping["integration"]["grid"].update(NR=24, NZ=22)
    mapping["output_grid"].update(NR=17, NZ=19)
    mapping["solver"].update(
        pf_relative_residual_failure=0.1,
        surface_max_relative_failure=0.2,
    )
    return case_from_mapping(mapping)


def test_custom_convergence_reuses_model_and_reports_parameter_changes() -> None:
    rows = run_custom_series(
        small_case(),
        [
            {
                "scan": "integration_grid",
                "value": "20x18",
                "integration_NR": 20,
                "integration_NZ": 18,
            },
            {
                "scan": "integration_grid",
                "value": "30x28",
                "integration_NR": 30,
                "integration_NZ": 28,
            },
            {
                "scan": "eta",
                "value": 1e-3,
                "eta": 1e-3,
            },
            {
                "scan": "green_epsilon_hat2",
                "value": 0.0,
                "green_epsilon_hat2": 0.0,
            },
        ],
    )
    assert len(rows) == 4
    assert all(row.matrix_rank == 7 for row in rows)
    assert all(np.all(np.isfinite(row.pf_currents_hat)) for row in rows)
    assert rows[0].plasma_current_hat != rows[1].plasma_current_hat
    assert rows[2].eta == 1e-3
    assert rows[3].green_epsilon_hat2 == 0.0
    assert all(row.lcfs_area_hat2 > row.matching_area_hat2 for row in rows)


def test_convergence_rejects_underdetermined_matching_count() -> None:
    try:
        run_custom_series(
            small_case(),
            [{"scan": "matching", "value": 6, "matching_point_count": 6}],
        )
    except ValueError as error:
        assert "below unknown" in str(error)
    else:
        raise AssertionError("underdetermined convergence variant was accepted")


@pytest.mark.slow
def test_required_50_100_200_source_grid_scan_executes() -> None:
    case = small_case()
    rows = run_custom_series(
        case,
        [
            {
                "scan": "integration_grid",
                "value": f"{count}x{count}",
                "integration_NR": count,
                "integration_NZ": count,
            }
            for count in (50, 100, 200)
        ],
    )
    assert [row.integration_NR for row in rows] == [50, 100, 200]
    assert all(row.matrix_rank == 7 and row.success for row in rows)
    assert abs(rows[1].plasma_current_hat - rows[2].plasma_current_hat) < abs(
        rows[0].plasma_current_hat - rows[2].plasma_current_hat
    )
