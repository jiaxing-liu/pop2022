from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from freeqdsk import geqdsk

from scripts.validate_external_geqdsk import (
    FIELD_ORDER,
    compare_payloads,
    freeqdsk_fields,
    internal_fields,
)
from solver.geqdsk.reader import read_geqdsk


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"


def test_freeqdsk_reads_every_canonical_field() -> None:
    reference = internal_fields(read_geqdsk(GFILE))
    candidate = freeqdsk_fields(GFILE, cocos=3)
    comparison = compare_payloads(reference, candidate)
    assert comparison["passed"], {
        name: result for name, result in comparison["fields"].items() if not result["passed"]
    }
    assert tuple(comparison["fields"]) == FIELD_ORDER
    assert all(
        record["maximum_absolute_difference"] == 0
        for record in comparison["fields"].values()
    )


def test_freeqdsk_native_psirz_is_R_Z_and_adapter_is_Z_R() -> None:
    with GFILE.open("r", encoding="ascii") as stream:
        native = geqdsk.read(stream, cocos=3)
    adapted = freeqdsk_fields(GFILE, cocos=3)
    assert native.psi.shape == (65, 67)
    assert adapted["PSIRZ"].shape == (67, 65)
    assert native.nx == adapted["NW"] == 65
    assert native.ny == adapted["NH"] == 67
