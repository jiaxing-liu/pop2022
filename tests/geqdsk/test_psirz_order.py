from __future__ import annotations

import numpy as np
import pytest

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.reader import parse_geqdsk
from solver.geqdsk.writer import serialize_geqdsk


def test_non_square_psirz_keeps_r_as_fastest_file_index(
    sample_geqdsk: GEQDSKData,
) -> None:
    assert sample_geqdsk.nw != sample_geqdsk.nh
    parsed = parse_geqdsk(serialize_geqdsk(sample_geqdsk))
    for j in range(sample_geqdsk.nh):
        for i in range(sample_geqdsk.nw):
            expected = 1000.0 * j + i + 0.123456789
            assert parsed.psirz_wb_per_rad[j, i] == pytest.approx(
                expected, rel=6e-10, abs=6e-10
            )
    np.testing.assert_allclose(parsed.r_grid_m, np.linspace(0.4, 1.6, 7))
    np.testing.assert_allclose(parsed.z_grid_m, np.linspace(-0.9, 1.1, 4))
