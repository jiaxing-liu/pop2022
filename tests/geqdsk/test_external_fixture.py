from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from scripts.validate_external_geqdsk import _external_fixture_report, sha256


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
FIXTURE = (
    ROOT / "reference" / "external" / "freeqdsk-0.5.2" / "test_2.geqdsk"
)


def test_freeqdsk_official_nonsquare_fixture_provenance() -> None:
    assert sha256(FIXTURE) == (
        "ed1b332fe2073f7ee8b63ea680904eab55901418de0f5e521c59bd0c12a86abd"
    )


def test_external_fixture_read_and_project_round_trip() -> None:
    result = _external_fixture_report(FIXTURE)
    assert result["grid"] == {"NW": 69, "NH": 175}
    assert result["psirz_shapes"]["project_Z_R"] == [175, 69]
    assert result["psirz_shapes"]["freeqdsk_native_R_Z"] == [69, 175]
    assert result["psirz_shapes"]["eqdsk_native_R_Z"] == [69, 175]
    assert result["direct_read"]["freeqdsk"]["passed"]
    assert result["direct_read"]["eqdsk"]["passed"]
    assert result["project_writer_round_trip"]["freeqdsk"]["passed"]
    assert result["project_writer_round_trip"]["eqdsk"]["passed"]
