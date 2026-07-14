from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from scripts.validate_external_geqdsk import (
    _round_trip_report,
    internal_fields,
)
from solver.geqdsk.reader import read_geqdsk


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"


def test_both_third_party_writers_round_trip_semantic_fields() -> None:
    reference = internal_fields(read_geqdsk(GFILE))
    result = _round_trip_report(GFILE, reference)
    for tool in ("freeqdsk", "eqdsk"):
        record = result[tool]
        assert record["comparison"]["passed"]
        assert not record["boundary_duplicate_endpoint"]
        assert record["limitr"] == 0
        assert "none" in record["cocos_conversion"]
    assert result["eqdsk"]["identified_cocos"] == 3


def test_round_trip_differences_obey_derived_e16_9_bound() -> None:
    reference = internal_fields(read_geqdsk(GFILE))
    result = _round_trip_report(GFILE, reference)
    for tool in ("freeqdsk", "eqdsk"):
        for field, record in result[tool]["comparison"]["fields"].items():
            assert record["passed"], (tool, field, record)
            if field not in {"NW", "NH", "NBBBS", "LIMITR"}:
                assert record["maximum_relative_difference"] <= 5.0e-9
