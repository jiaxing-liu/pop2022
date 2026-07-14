from __future__ import annotations

import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reference/expected_outputs/symmetric_baseline_convergence.json"


def test_frozen_standard_report_contains_every_required_scan() -> None:
    report = json.loads(REPORT.read_text())
    assert report["success"] is True
    assert report["scan_order"] == [
        "integration_grid",
        "eta",
        "matching_point_count",
        "canonical_curve_points",
        "green_epsilon_hat2",
    ]
    assert [row["value"] for row in report["integration_grid"]["rows"]] == [
        "50x50",
        "100x100",
        "200x200",
    ]
    assert [row["value"] for row in report["eta"]["rows"]] == [
        1e-2,
        1e-3,
        1e-4,
        1e-5,
        1e-6,
    ]
    assert [row["value"] for row in report["matching_point_count"]["rows"]] == [
        14,
        28,
        50,
        100,
        200,
    ]
    assert [row["value"] for row in report["canonical_curve_points"]["rows"]] == [
        128,
        256,
        512,
        720,
    ]
    assert [row["value"] for row in report["green_epsilon_hat2"]["rows"]] == [
        0.0,
        1e-14,
        1e-12,
        1e-10,
        1e-8,
    ]


def test_frozen_rows_are_finite_full_rank_and_meet_declared_convergence_gates() -> None:
    report = json.loads(REPORT.read_text())
    for name in report["scan_order"]:
        series = report[name]
        assert series["all_success"] is True
        assert series["converged"] is True
        for metric, threshold in series["convergence_criteria"].items():
            assert series["observed_change"][metric] <= threshold
        for row in series["rows"]:
            assert row["success"] is True
            assert row["matrix_rank"] == 7
            assert np.all(np.isfinite(row["pf_currents_hat"]))
            assert np.all(np.isfinite(row["coefficients_hat"]))
            assert row["change_from_reference"]["coefficient_maximum_absolute"] == 0.0
            assert row["elapsed_time_s"] > 0.0


def test_frozen_grid_scan_quantifies_condition_amplified_current_change() -> None:
    report = json.loads(REPORT.read_text())
    grid = report["integration_grid"]
    # J_phi integral itself is much more stable than individual currents in the
    # roughly 1e9-conditioned PF basis; both explicit gates must nevertheless pass.
    assert grid["observed_change"]["plasma_current_relative"] < 2e-4
    assert 0.01 < grid["observed_change"]["pf_current_l2_relative"] < 0.05
