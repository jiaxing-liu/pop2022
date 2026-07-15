from __future__ import annotations

import hashlib
import json
from pathlib import Path

from solver.geqdsk.reader import read_geqdsk


ROOT = Path("reference/expected_outputs/free_boundary_m6_geqdsk_validation")


def test_m6_nonzero_exact_geqdsk_validation_artifact_is_truthful() -> None:
    document = json.loads((ROOT / "validation.json").read_text(encoding="utf-8"))
    gfile = ROOT / "gfile"
    assert document["validation_only"] is True
    assert document["production_ready"] is False
    assert document["status"] == "passed_validation_only"
    assert document["success"] is True
    assert document["local_domain"]["exact_geqdsk_qualified"] is False
    assert document["local_domain"]["production_ready"] is False
    assert len(document["qualification_report_sha256"]) == 64
    assert len(document["qualification_commit"]) in {40, 64}
    assert (
        document["ephemeral_validation_domain_certificate_id"]
        != document["local_domain"]["certificate_id"]
    )
    assert document["state"]["current_norm"] > 0.0
    assert document["state"]["current_norm"] <= 0.02000001
    assert document["build"]["status"] == "qualified_exact"
    assert document["build"]["q_profile"]["status"] == "success_with_warnings"
    assert document["external_validation"]["status"] == "PASS_WITH_LIMITATIONS"
    assert document["external_validation"]["compatibility_checks_passed"] is True
    assert document["external_validation"]["cocos"]["selected_with_frozen_inputs"] == 3
    assert all(
        value["passed"]
        for value in document["external_validation"]["direct_read"].values()
    )
    assert all(
        value["comparison"]["passed"]
        for value in document["external_validation"]["third_party_round_trip"].values()
    )
    assert hashlib.sha256(gfile.read_bytes()).hexdigest() == document["gfile"]["sha256"]
    data = read_geqdsk(gfile)
    assert (data.nh, data.nw) == (document["gfile"]["NH"], document["gfile"]["NW"])
