from __future__ import annotations

import re

import numpy as np
import pytest

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.reader import GEQDSKParseError, parse_geqdsk, read_geqdsk
from solver.geqdsk.writer import serialize_geqdsk, write_geqdsk


def test_reader_accepts_d_exponents_and_varied_numeric_line_breaks(
    sample_geqdsk: GEQDSKData,
) -> None:
    standard = serialize_geqdsk(sample_geqdsk).replace("E", "D")
    header, body = standard.split("\n", 1)
    tokens = re.findall(r"[+-]?(?:\d+\.\d*|\d+)(?:D[+-]?\d+)?", body)
    varied = header + "\n" + "\n".join(
        " ".join(tokens[start : start + 3]) for start in range(0, len(tokens), 3)
    )
    parsed = parse_geqdsk(varied)
    assert parsed.nw == 7 and parsed.nh == 4
    np.testing.assert_allclose(parsed.psirz_wb_per_rad, sample_geqdsk.psirz_wb_per_rad)
    assert parsed.nbbbs == sample_geqdsk.nbbbs
    assert parsed.limitr == 0


def test_file_reader_and_writer(sample_geqdsk: GEQDSKData, tmp_path) -> None:
    path = write_geqdsk(sample_geqdsk, tmp_path / "g000001.00001")
    parsed = read_geqdsk(path)
    assert parsed.case_label == sample_geqdsk.case_label
    assert path.read_bytes().endswith(b"\n")


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda text: text[: text.rfind("\n", 0, -1)], "field count|truncated"),
        (lambda text: text.replace("-4.000000000E-02", "-3.000000000E-02", 1), "SIMAG"),
        (lambda text: text + "NOT_NUMERIC\n", "content"),
    ],
)
def test_reader_rejects_truncated_inconsistent_or_nonnumeric_files(
    sample_geqdsk: GEQDSKData, mutation, message: str
) -> None:
    with pytest.raises(GEQDSKParseError, match=message):
        parse_geqdsk(mutation(serialize_geqdsk(sample_geqdsk)))
