from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("freeqdsk")
pytest.importorskip("eqdsk")

from eqdsk import EQDSKInterface

from scripts.validate_external_geqdsk import (
    _cocos_report,
    internal_fields,
)
from solver.geqdsk.reader import read_geqdsk


pytestmark = pytest.mark.external_geqdsk
ROOT = Path(__file__).resolve().parents[2]
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"


def test_frozen_signs_uniquely_identify_cocos_3(tmp_path: Path) -> None:
    suffixed = tmp_path / "canonical.geqdsk"
    suffixed.write_bytes(GFILE.read_bytes())
    fields = internal_fields(read_geqdsk(GFILE))
    result = _cocos_report(suffixed, fields)
    assert result["possible_without_external_orientation_or_units"] == [3, 4, 13, 14]
    assert result["selected_with_frozen_inputs"] == 3
    assert result["eqdsk_identified"] == 3
    assert result["cocos_parameters"] == {
        "exp_Bp": 0,
        "sign_Bp": -1,
        "sign_R_phi_Z": 1,
        "sign_rho_theta_phi": -1,
    }
    assert result["frozen_inputs"]["CURRENT_sign"] == -1
    assert result["frozen_inputs"]["BCENTR_sign"] == 1
    assert result["frozen_inputs"]["FPOL_sign"] == 1
    assert result["frozen_inputs"]["QPSI_sign"] == 1


def test_eqdsk_default_conversion_must_be_explicitly_disabled(tmp_path: Path) -> None:
    suffixed = tmp_path / "canonical.geqdsk"
    suffixed.write_bytes(GFILE.read_bytes())
    raw = EQDSKInterface.from_file(suffixed, no_cocos=True)
    converted = EQDSKInterface.from_file(suffixed, from_cocos=3)
    assert converted.cocos.index == 11
    assert np.isclose(converted.psibdry, -2.0 * np.pi * raw.psibdry)
    assert np.isclose(converted.cplasma, raw.cplasma)
    assert np.allclose(converted.fpol, raw.fpol)
    assert np.allclose(converted.qpsi, -raw.qpsi)
    assert np.allclose(converted.pprime, -raw.pprime / (2.0 * np.pi))
    assert np.allclose(converted.ffprime, -raw.ffprime / (2.0 * np.pi))


def test_current_q_and_field_signs_are_cocos_3_consistent() -> None:
    fields = internal_fields(read_geqdsk(GFILE))
    sign_ip = int(np.sign(fields["CURRENT"]))
    sign_b0 = int(np.sign(fields["BCENTR"]))
    sign_q = int(np.sign(np.asarray(fields["QPSI"])[0]))
    sign_psi_to_boundary = int(np.sign(fields["SIBRY"] - fields["SIMAG"]))
    assert sign_ip * sign_psi_to_boundary == -1  # sigma_Bp
    assert sign_ip * sign_b0 * sign_q == -1  # sigma_(rho,theta,phi)
    assert np.all(np.asarray(fields["FPOL"]) > 0.0)
    assert fields["SIMAG"] < fields["SIBRY"]
