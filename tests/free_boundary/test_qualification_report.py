from __future__ import annotations

import json
from pathlib import Path


REPORT = Path("reference/expected_outputs/free_boundary_m5_qualification.json")


def test_frozen_m5_qualification_report_is_complete_and_truthful():
    document = json.loads(REPORT.read_text(encoding="utf-8"))
    assert document["model"] == "solovev_free_boundary_fixed_ip_paxis"
    assert document["milestone"] == "M5"
    assert document["success"] is True
    assert document["qualification_status"] == "experimental_unqualified"
    assert document["exact_geqdsk_qualified"] is False
    assert document["geqdsk_export_allowed"] is False
    assert document["anchor"]["state_id"] == (
        "c8acce8edd438599351d57733cfdd5f0f64bfef50d56fceaff505b1fd6d3ae57"
    )
    for name in (
        "positive",
        "negative",
        "combined",
        "combined_refined",
        "positive_then_return_to_anchor",
    ):
        path = document["paths"][name]
        assert path["success"] is True
        assert path["completed_progress"] == 1.0
        assert path["rejected_attempts"] == 0
        state = path["final_state"]
        assert state["nonlinear_relative_update"] <= 1.0e-8
        assert state["pde_relative_residual"] <= 1.0e-8
        assert state["green_boundary_relative_residual"] <= 1.0e-8
        assert state["qualification_status"] == "experimental_unqualified"
        assert state["exact_geqdsk_qualified"] is False
        assert state["geqdsk_export_allowed"] is False
    for comparison in ("combined_path_refinement", "up_down_recovery"):
        values = document[comparison]
        assert values["success"] is True
        assert values["failures"] == []
        for name, threshold in document["comparison_thresholds"].items():
            assert values[name] <= threshold
