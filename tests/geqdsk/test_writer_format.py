from __future__ import annotations

import math
import re

import numpy as np

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.writer import serialize_geqdsk


FLOAT_FIELD = re.compile(r"[ +-]\d\.\d{9}E[+-]\d{2}")


def test_header_and_fixed_record_formats(sample_geqdsk: GEQDSKData) -> None:
    text = serialize_geqdsk(sample_geqdsk)
    lines = text.splitlines()
    assert len(lines[0]) == 60
    assert lines[0][:48] == f"{sample_geqdsk.case_label:<48}"
    assert [lines[0][48:52], lines[0][52:56], lines[0][56:60]] == [
        "   0",
        "   7",
        "   4",
    ]

    float_line_count = (
        4
        + 5 * math.ceil(sample_geqdsk.nw / 5)
        + math.ceil(sample_geqdsk.nw * sample_geqdsk.nh / 5)
    )
    count_line_index = 1 + float_line_count
    for line in lines[1:count_line_index]:
        assert 1 <= len(line) // 16 <= 5
        assert len(line) % 16 == 0
        assert all(
            FLOAT_FIELD.fullmatch(line[start : start + 16])
            for start in range(0, len(line), 16)
        )
    assert lines[count_line_index] == f"{sample_geqdsk.nbbbs:5d}{0:5d}"


def test_independent_fixed_width_parser_sees_exact_scalar_repeats_and_order(
    sample_geqdsk: GEQDSKData,
) -> None:
    lines = serialize_geqdsk(sample_geqdsk).splitlines()
    numeric_fields: list[float] = []
    count_index = None
    for index, line in enumerate(lines[1:], start=1):
        if len(line) == 10 and re.fullmatch(r"\s*\d+\s+\d+", line):
            count_index = index
            break
        numeric_fields.extend(
            float(line[start : start + 16]) for start in range(0, len(line), 16)
        )
    assert count_index is not None
    assert numeric_fields[7] == numeric_fields[11]
    assert numeric_fields[5] == numeric_fields[13]
    assert numeric_fields[6] == numeric_fields[15]
    assert numeric_fields[8] == numeric_fields[17]
    psirz_start = 20 + 4 * sample_geqdsk.nw
    np.testing.assert_allclose(
        numeric_fields[psirz_start : psirz_start + sample_geqdsk.nw * sample_geqdsk.nh],
        sample_geqdsk.psirz_wb_per_rad.reshape(-1, order="C"),
        rtol=6e-10,
        atol=6e-10,
    )
