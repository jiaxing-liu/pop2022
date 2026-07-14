from __future__ import annotations

from dataclasses import replace

import numpy as np

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.validation import validate_geqdsk_data


def manufactured_equilibrium_data() -> GEQDSKData:
    nw, nh = 41, 43
    R = np.linspace(0.5, 1.5, nw)
    Z = np.linspace(-0.5, 0.5, nh)
    RR, ZZ = np.meshgrid(R, Z, indexing="xy")
    psirz = (RR - 1.0) ** 2 + ZZ**2
    theta = np.linspace(0.0, 2.0 * np.pi, 128, endpoint=False)
    radius = 0.3
    psi = np.linspace(0.0, radius**2, nw)
    return GEQDSKData(
        case_label="MANUFACTURED BOUNDARY VALIDATION",
        nw=nw,
        nh=nh,
        rdim_m=1.0,
        zdim_m=1.0,
        rcentr_m=1.0,
        rleft_m=0.5,
        zmid_m=0.0,
        rmaxis_m=1.0,
        zmaxis_m=0.0,
        simag_wb_per_rad=0.0,
        sibry_wb_per_rad=radius**2,
        bcentr_t=2.0,
        current_a=-1.0e6,
        fpol_m_t=np.full(nw, 2.0),
        pres_pa=1.0e5 - 2.0e5 * psi,
        ffprim_t=np.zeros(nw),
        pprime_pa_per_wb_per_rad=np.full(nw, -2.0e5),
        psirz_wb_per_rad=psirz,
        qpsi=np.linspace(1.0, 2.0, nw),
        rbbbs_m=1.0 + radius * np.cos(theta),
        zbbbs_m=radius * np.sin(theta),
        rlim_m=np.array([]),
        zlim_m=np.array([]),
    )


def test_boundary_flux_orientation_containment_and_profiles_validate() -> None:
    result = validate_geqdsk_data(manufactured_equilibrium_data())
    assert result.success, result.errors
    assert result.boundary_contains_axis
    assert result.boundary_signed_area_m2 > 0.0
    assert result.maximum_boundary_relative_flux_error < 0.01


def test_reversed_or_duplicate_boundary_is_rejected() -> None:
    data = manufactured_equilibrium_data()
    reversed_result = validate_geqdsk_data(
        replace(data, rbbbs_m=data.rbbbs_m[::-1], zbbbs_m=data.zbbbs_m[::-1])
    )
    assert not reversed_result.success
    assert any("counter-clockwise" in error for error in reversed_result.errors)

    duplicate_result = validate_geqdsk_data(
        replace(
            data,
            rbbbs_m=np.r_[data.rbbbs_m, data.rbbbs_m[0]],
            zbbbs_m=np.r_[data.zbbbs_m, data.zbbbs_m[0]],
        )
    )
    assert not duplicate_result.success
    assert any("duplicate" in error for error in duplicate_result.errors)


def test_profile_quantization_allowance_does_not_hide_physical_inconsistency() -> None:
    data = manufactured_equilibrium_data()
    invalid = replace(data, ffprim_t=np.full(data.nw, 0.2))
    result = validate_geqdsk_data(invalid)
    assert not result.success
    assert any("FPOL/FFPRIM" in error for error in result.errors)
