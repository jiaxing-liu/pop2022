"""Strict writer for the supplied ``6a8,3i4`` / ``5e16.9`` GEQDSK format."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike

from solver.geqdsk.model import GEQDSKData


def _format_float(value: float) -> str:
    field = f"{float(value):16.9E}"
    if len(field) != 16:
        raise ValueError(f"value {value!r} does not fit GEQDSK e16.9")
    return field


def _float_block(values: ArrayLike) -> str:
    flat = np.asarray(values, dtype=np.float64).reshape(-1)
    if not np.all(np.isfinite(flat)):
        raise ValueError("cannot write nonfinite GEQDSK values")
    lines = [
        "".join(_format_float(value) for value in flat[start : start + 5])
        for start in range(0, len(flat), 5)
    ]
    return "".join(line + "\n" for line in lines)


def serialize_geqdsk(data: GEQDSKData) -> str:
    """Serialize one payload; ``PSIRZ`` is flattened with R varying fastest."""

    header = (
        f"{data.case_label:<48}"
        f"{data.idum:4d}{data.nw:4d}{data.nh:4d}\n"
    )
    scalars = np.array(
        [
            data.rdim_m,
            data.zdim_m,
            data.rcentr_m,
            data.rleft_m,
            data.zmid_m,
            data.rmaxis_m,
            data.zmaxis_m,
            data.simag_wb_per_rad,
            data.sibry_wb_per_rad,
            data.bcentr_t,
            data.current_a,
            data.simag_wb_per_rad,
            0.0,
            data.rmaxis_m,
            0.0,
            data.zmaxis_m,
            0.0,
            data.sibry_wb_per_rad,
            0.0,
            0.0,
        ],
        dtype=np.float64,
    )
    boundary_pairs = np.column_stack((data.rbbbs_m, data.zbbbs_m)).reshape(-1)
    limiter_pairs = np.column_stack((data.rlim_m, data.zlim_m)).reshape(-1)
    return "".join(
        (
            header,
            _float_block(scalars),
            _float_block(data.fpol_m_t),
            _float_block(data.pres_pa),
            _float_block(data.ffprim_t),
            _float_block(data.pprime_pa_per_wb_per_rad),
            _float_block(data.psirz_wb_per_rad.reshape(-1, order="C")),
            _float_block(data.qpsi),
            f"{data.nbbbs:5d}{data.limitr:5d}\n",
            _float_block(boundary_pairs),
            _float_block(limiter_pairs),
        )
    )


def write_geqdsk(data: GEQDSKData, path: str | Path) -> Path:
    destination = Path(path)
    destination.write_text(serialize_geqdsk(data), encoding="ascii", newline="\n")
    return destination
