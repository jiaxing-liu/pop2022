from __future__ import annotations

import json
from pathlib import Path


def test_pre_browser_compute_budget_records_scientific_paths_and_decision_gate() -> None:
    document = json.loads(
        Path("reference/expected_outputs/m7_compute_budget.json").read_text(encoding="utf-8")
    )
    assert document["purpose"] == "pre_browser_deployment_decision"
    assert document["success"] is True
    assert document["interpretation"]["deployment_decision_required_before_m8"] is False
    assert document["interpretation"]["owner_decision"] == (
        "single_python_kernel_on_local_containerized_server"
    )
    assert document["interpretation"]["browser_scientific_kernel_rewrite"] is False
    rows = {row["name"]: row for row in document["measurements"]}
    assert rows["exact_state_frozen_source_preview_zero_delta"]["wall_time_s"] > 0.0
    assert rows["exact_free_boundary_endpoint_continuation"]["wall_time_s"] > (
        10.0 * rows["exact_state_frozen_source_preview_zero_delta"]["wall_time_s"]
    )
    assert rows["exact_endpoint_geqdsk_build"]["wall_time_s"] > 0.0
    assert rows["exact_endpoint_geqdsk_write"]["wall_time_s"] > 0.0
    assert document["inputs"]["grid"] == {"NR": 129, "NZ": 131}
    assert document["exact_endpoint"]["continuation_attempts"] >= 1
    assert document["exact_preview"]["anchor_kind"] == "free_boundary_exact_anchor"
    assert document["exact_preview"]["exact_state_id"] == (
        document["inputs"]["exact_anchor_id"]
    )
    assert document["exact_preview"]["is_equilibrium"] is False
    assert document["exact_preview"]["geqdsk_export_allowed"] is False
    assert document["exact_geqdsk"]["state_id"] == document["exact_endpoint"]["state_id"]
    assert document["exact_geqdsk"]["production_ready"] is True
    assert len(document["exact_geqdsk"]["gfile_sha256"]) == 64
    dependencies = document["platform"]["dependencies"]
    assert all(dependencies[name] for name in ("numpy", "scipy", "sympy", "matplotlib"))
