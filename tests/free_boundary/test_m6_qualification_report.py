from __future__ import annotations

import json
from pathlib import Path


REPORT = Path("reference/expected_outputs/free_boundary_m6_qualification.json")


def test_frozen_m6_local_domain_report_is_truthful_about_scope_and_stress_limit() -> None:
    document = json.loads(REPORT.read_text(encoding="utf-8"))
    assert document["format_version"] == "1.0.0"
    assert document["milestone"] == "M6"
    assert document["success"] is True
    assert document["status"] == "passed"
    assert document["anchor"]["state_id"] == (
        "e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83"
    )
    assert len(document["paths"]) == 18
    assert all(row["success"] for row in document["paths"].values())
    assert all(row["success"] for row in document["path_checks"].values())
    certification = document["mesh_certification"]
    assert certification["required_scans_success"] is True
    assert certification["diagnostic_scan_names"] == [
        "mesh_coarse_97x99",
        "mesh_high_257x261",
    ]
    scans = document["mesh_box_parameter_scans"]
    for name in certification["required_scan_names"]:
        assert scans[name]["qualification_role"] == "required_local_domain_gate"
        assert scans[name]["success"] is True
    high = scans["mesh_high_257x261"]
    assert high["qualification_role"] == "diagnostic_out_of_scope"
    assert high["success"] is False
    assert high["solver_status"] == "nonlinear_not_converged"
    assert high["solver_errors"][0].startswith("nonlinear_not_converged:")
    assert document["failure_mutations"]["success"] is True
    assert document["checkpoint_reuse"]["anchor_id"] == document["anchor"]["state_id"]
