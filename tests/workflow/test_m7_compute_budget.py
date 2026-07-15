from __future__ import annotations

import json
from pathlib import Path


def test_pre_browser_compute_budget_records_scientific_paths_and_decision_gate() -> None:
    document = json.loads(
        Path("reference/expected_outputs/m7_compute_budget.json").read_text(encoding="utf-8")
    )
    assert document["purpose"] == "pre_browser_deployment_decision"
    assert document["success"] is True
    assert document["interpretation"]["deployment_decision_required_before_m8"] is True
    rows = {row["name"]: row for row in document["measurements"]}
    assert rows["frozen_source_preview_zero_delta"]["wall_time_s"] > 0.0
    assert rows["exact_free_boundary_endpoint_continuation"]["wall_time_s"] > (
        10.0 * rows["frozen_source_preview_zero_delta"]["wall_time_s"]
    )
    assert document["inputs"]["grid"] == {"NR": 129, "NZ": 131}
    assert document["exact_endpoint"]["continuation_attempts"] >= 1
