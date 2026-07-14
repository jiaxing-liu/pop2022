from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from eqdsk import EQDSKInterface

from scripts.validate_external_geqdsk import (
    compare_payloads,
    eqdsk_fields,
    internal_fields,
)
from solver.geqdsk.reader import read_geqdsk


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"


def test_eqdsk_reads_every_canonical_field() -> None:
    reference = internal_fields(read_geqdsk(GFILE))
    candidate = eqdsk_fields(GFILE)
    comparison = compare_payloads(reference, candidate)
    assert comparison["passed"], {
        name: result for name, result in comparison["fields"].items() if not result["passed"]
    }
    assert all(
        record["maximum_absolute_difference"] == 0
        for record in comparison["fields"].values()
    )


def test_eqdsk_native_psirz_is_R_Z(tmp_path: Path) -> None:
    suffixed = tmp_path / "canonical.geqdsk"
    suffixed.write_bytes(GFILE.read_bytes())
    native = EQDSKInterface.from_file(suffixed, no_cocos=True)
    adapted = eqdsk_fields(suffixed)
    assert native.psi.shape == (65, 67)
    assert adapted["PSIRZ"].shape == (67, 65)
    assert native.nx == adapted["NW"] == 65
    assert native.nz == adapted["NH"] == 67
