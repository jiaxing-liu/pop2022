from __future__ import annotations

import json
from pathlib import Path


REPORT = Path("reference/expected_outputs/free_boundary_m5_qualification.json")


def test_frozen_m5_qualification_report_is_complete_and_truthful():
    document = json.loads(REPORT.read_text(encoding="utf-8"))
    assert document["format_version"] == "1.0.0"
    assert document["solver_version"] == "0.1.0+source"
    assert document["git_commit"] == "9889904484f76b15addac942eeecc09caefaf3e0"
    assert document["model"] == "solovev_free_boundary_fixed_ip_paxis"
    assert document["milestone"] == "M5"
    assert document["success"] is True
    assert document["qualification_status"] == "experimental_unqualified"
    assert document["exact_geqdsk_qualified"] is False
    assert document["geqdsk_export_allowed"] is False
    assert document["anchor"]["state_id"] == (
        "e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83"
    )
    assert document["anchor"]["exact_anchor_id"] == document["anchor"]["state_id"]
    assert document["path_step_caps"] == {"coarse": 0.125, "refined": 0.0625}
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
        assert state["exact_anchor_id"] == document["anchor"]["state_id"]
    for name in ("combined_refined", "positive_then_return_to_anchor"):
        assert max(
            row["step_size"] for row in document["paths"][name]["attempts"]
        ) <= document["path_step_caps"]["refined"]
    for comparison in ("combined_path_refinement", "up_down_recovery"):
        values = document[comparison]
        assert values["success"] is True
        assert values["failures"] == []
        for name, threshold in document["comparison_thresholds"].items():
            assert values[name] <= threshold
