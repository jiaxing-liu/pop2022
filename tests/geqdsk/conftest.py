from __future__ import annotations

import numpy as np
import pytest

from solver.geqdsk.model import GEQDSKData


@pytest.fixture
def sample_geqdsk() -> GEQDSKData:
    nw, nh = 7, 4
    psirz = np.fromfunction(lambda j, i: 1000.0 * j + i + 0.123456789, (nh, nw))
    theta = np.linspace(0.0, 2.0 * np.pi, 9, endpoint=False)
    return GEQDSKData(
        case_label="OPENFUSIONLAB RECTANGULAR ORDER TEST",
        idum=0,
        nw=nw,
        nh=nh,
        rdim_m=1.2,
        zdim_m=2.0,
        rcentr_m=1.7,
        rleft_m=0.4,
        zmid_m=0.1,
        rmaxis_m=1.1,
        zmaxis_m=0.05,
        simag_wb_per_rad=-0.04,
        sibry_wb_per_rad=0.12,
        bcentr_t=-2.3,
        current_a=-1.23456789e6,
        fpol_m_t=np.linspace(-4.1, -4.4, nw),
        pres_pa=np.linspace(2.0e5, 0.0, nw),
        ffprim_t=np.full(nw, 2.7),
        pprime_pa_per_wb_per_rad=np.full(nw, -1.25e6),
        psirz_wb_per_rad=psirz,
        qpsi=np.linspace(-1.1, -3.7, nw),
        rbbbs_m=1.1 + 0.3 * np.cos(theta),
        zbbbs_m=0.05 + 0.6 * np.sin(theta),
        rlim_m=np.array([], dtype=float),
        zlim_m=np.array([], dtype=float),
    )
