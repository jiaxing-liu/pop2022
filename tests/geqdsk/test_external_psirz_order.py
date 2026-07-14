from __future__ import annotations

import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from scripts.validate_external_geqdsk import _synthetic_order_report
from scripts.validate_external_geqdsk import fortran_e16_9_absolute_tolerance


pytestmark = pytest.mark.external_geqdsk


def test_r_plus_ten_z_nonsquare_order_with_ten_asymmetric_samples() -> None:
    result = _synthetic_order_report()
    assert result["formula"] == "psi_test(R,Z) = R + 10 Z"
    assert result["grid"] == {"NW": 11, "NH": 7}
    assert result["internal_shape_Z_R"] == [7, 11]
    assert result["freeqdsk_native_shape_R_Z"] == [11, 7]
    assert result["eqdsk_native_shape_R_Z"] == [11, 7]
    assert result["freeqdsk"]["passed"]
    assert result["eqdsk"]["passed"]
    assert len(result["samples"]) == 10
    for sample in result["samples"]:
        tolerance = float(fortran_e16_9_absolute_tolerance(sample["internal"]))
        assert abs(sample["internal"] - sample["freeqdsk"]) <= tolerance
        assert abs(sample["internal"] - sample["eqdsk"]) <= tolerance
