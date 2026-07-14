from __future__ import annotations

from dataclasses import fields

import numpy as np

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.reader import parse_geqdsk
from solver.geqdsk.writer import serialize_geqdsk


ARRAY_FIELDS = {
    "fpol_m_t",
    "pres_pa",
    "ffprim_t",
    "pprime_pa_per_wb_per_rad",
    "psirz_wb_per_rad",
    "qpsi",
    "rbbbs_m",
    "zbbbs_m",
    "rlim_m",
    "zlim_m",
}


def test_all_geqdsk_fields_round_trip_with_format_precision(
    sample_geqdsk: GEQDSKData,
) -> None:
    parsed = parse_geqdsk(serialize_geqdsk(sample_geqdsk))
    for field in fields(GEQDSKData):
        expected = getattr(sample_geqdsk, field.name)
        actual = getattr(parsed, field.name)
        if field.name in ARRAY_FIELDS:
            np.testing.assert_allclose(actual, expected, rtol=6e-10, atol=6e-10)
        elif isinstance(expected, float):
            np.testing.assert_allclose(actual, expected, rtol=6e-10, atol=6e-10)
        else:
            assert actual == expected
