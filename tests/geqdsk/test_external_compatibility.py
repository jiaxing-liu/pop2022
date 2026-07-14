from __future__ import annotations

from dataclasses import replace

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.validation import independent_fixed_width_check
from solver.geqdsk.writer import serialize_geqdsk


def test_independent_fixed_width_parser_accepts_writer_and_r_fast_order(
    sample_geqdsk: GEQDSKData,
) -> None:
    result = independent_fixed_width_check(
        serialize_geqdsk(sample_geqdsk), sample_geqdsk
    )
    assert result.success, result.message
    assert (result.nw, result.nh) == (7, 4)
    assert result.nbbbs == sample_geqdsk.nbbbs and result.limitr == 0
    assert result.psirz_maximum_absolute_difference < 1e-6


def test_independent_parser_detects_psirz_transposition(
    sample_geqdsk: GEQDSKData,
) -> None:
    transposed_sequence = sample_geqdsk.psirz_wb_per_rad.T.reshape(-1)
    wrong = replace(
        sample_geqdsk,
        psirz_wb_per_rad=transposed_sequence.reshape(
            sample_geqdsk.nh, sample_geqdsk.nw
        ),
    )
    result = independent_fixed_width_check(serialize_geqdsk(wrong), sample_geqdsk)
    assert not result.success
    assert "mismatch" in result.message
