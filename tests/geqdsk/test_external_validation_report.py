from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from scripts.validate_external_geqdsk import FIELD_ORDER, sha256


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"
REPORT = (
    ROOT
    / "reference"
    / "expected_outputs"
    / "external_geqdsk_validation.json"
)


def test_frozen_external_validation_report_matches_canonical_file() -> None:
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["status"] == "PASS_WITH_LIMITATIONS"
    assert data["compatibility_checks_passed"]
    assert data["gfile"]["sha256"] == sha256(GFILE)
    assert data["gfile"]["sha256"] == (
        "878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5"
    )
    assert data["tools"]["freeqdsk"] == "0.5.2"
    assert data["tools"]["eqdsk"] == "0.8.0"
    assert data["cocos"]["selected_with_frozen_inputs"] == 3
    for tool in ("freeqdsk", "eqdsk"):
        assert data["direct_read"][tool]["passed"]
        assert set(data["direct_read"][tool]["fields"]) == set(FIELD_ORDER)
        assert data["third_party_round_trip"][tool]["comparison"]["passed"]
