from __future__ import annotations

import numpy as np
import pytest

from solver.geqdsk.profiles import (
    FProfileConfig,
    PressureProfileConfig,
    build_solovev_profiles,
)
from solver.reference.units import PhysicalScale


def baseline_profiles(*, simag: float = 0.0, sibry: float = 0.03):
    scale = PhysicalScale(1.8, 2.7)
    return build_solovev_profiles(
        simag_wb_per_rad=simag,
        sibry_wb_per_rad=sibry,
        nw=33,
        a_hat=1.2,
        b_hat=-1.0,
        scale=scale,
        pressure=PressureProfileConfig(
            reference_surface="boundary",
            reference_pressure_pa=0.0,
            negative_policy="error",
        ),
        f_profile=FProfileConfig(
            reference_surface="boundary",
            reference_f_m_t=5.4,
            branch_sign=1,
        ),
    )


def test_boundary_referenced_profiles_have_verified_signs_and_consistency() -> None:
    profiles = baseline_profiles()
    assert profiles.psi_wb_per_rad[0] == 0.0
    assert profiles.psi_wb_per_rad[-1] == 0.03
    assert profiles.pres_pa[-1] == pytest.approx(0.0, abs=1e-12)
    assert profiles.pres_pa[0] > profiles.pres_pa[-1]
    assert np.all(profiles.pprime_pa_per_wb_per_rad < 0.0)
    assert np.all(profiles.ffprim_t > 0.0)
    assert profiles.fpol_m_t[-1] == pytest.approx(5.4)
    assert profiles.production_ready
    assert not profiles.warnings
    assert profiles.consistency.maximum_pressure_reconstruction_error_pa == 0.0
    assert profiles.consistency.maximum_f_squared_reconstruction_error_m2_t2 < 1e-14
    assert profiles.consistency.maximum_pprime_finite_difference_error < 2e-7
    assert profiles.consistency.maximum_ffprim_finite_difference_error < 2e-11


def test_decreasing_flux_grid_still_runs_axis_to_boundary() -> None:
    scale = PhysicalScale(1.4, 3.0)
    profiles = build_solovev_profiles(
        simag_wb_per_rad=0.08,
        sibry_wb_per_rad=0.02,
        nw=17,
        a_hat=-0.3,
        b_hat=0.4,
        scale=scale,
        pressure=PressureProfileConfig("axis", 1.0e6, "error"),
        f_profile=FProfileConfig("axis", -4.2, -1),
    )
    assert np.all(np.diff(profiles.psi_wb_per_rad) < 0.0)
    assert profiles.psi_wb_per_rad[0] == pytest.approx(0.08)
    assert profiles.psi_wb_per_rad[-1] == pytest.approx(0.02)
    assert profiles.fpol_m_t[0] == pytest.approx(-4.2)
    assert profiles.production_ready


def test_explicit_reference_surface_is_supported_only_inside_flux_interval() -> None:
    scale = PhysicalScale(1.0, 1.0)
    profiles = build_solovev_profiles(
        simag_wb_per_rad=-0.2,
        sibry_wb_per_rad=0.4,
        nw=9,
        a_hat=0.0,
        b_hat=0.0,
        scale=scale,
        pressure=PressureProfileConfig("explicit", 1234.0, "error", 0.1),
        f_profile=FProfileConfig("explicit", 2.0, 1, -0.1),
    )
    np.testing.assert_allclose(profiles.pres_pa, 1234.0)
    np.testing.assert_allclose(profiles.fpol_m_t, 2.0)
    with pytest.raises(ValueError, match="between SIMAG and SIBRY"):
        build_solovev_profiles(
            simag_wb_per_rad=-0.2,
            sibry_wb_per_rad=0.4,
            nw=9,
            a_hat=0.0,
            b_hat=0.0,
            scale=scale,
            pressure=PressureProfileConfig("explicit", 0.0, "error", 0.5),
            f_profile=FProfileConfig("axis", 2.0, 1),
        )


def test_negative_pressure_never_clips_and_obeys_explicit_policy() -> None:
    scale = PhysicalScale(1.0, 1.0)
    keywords = dict(
        simag_wb_per_rad=0.0,
        sibry_wb_per_rad=0.1,
        nw=7,
        a_hat=1.0,
        b_hat=0.0,
        scale=scale,
        f_profile=FProfileConfig("axis", 1.0, 1),
    )
    with pytest.raises(ValueError, match="pressure is negative"):
        build_solovev_profiles(
            **keywords,
            pressure=PressureProfileConfig("axis", 0.0, "error"),
        )
    profiles = build_solovev_profiles(
        **keywords,
        pressure=PressureProfileConfig("axis", 0.0, "warn_experimental"),
    )
    assert np.min(profiles.pres_pa) < 0.0
    assert not profiles.production_ready
    assert any("experimental" in warning for warning in profiles.warnings)


def test_negative_f_squared_is_fatal() -> None:
    scale = PhysicalScale(1.0, 2.0)
    with pytest.raises(ValueError, match=r"F\^2 is negative"):
        build_solovev_profiles(
            simag_wb_per_rad=0.0,
            sibry_wb_per_rad=1.0,
            nw=11,
            a_hat=0.0,
            b_hat=1.0,
            scale=scale,
            pressure=PressureProfileConfig("axis", 0.0, "error"),
            f_profile=FProfileConfig("axis", 0.1, 1),
        )


@pytest.mark.parametrize(
    "configuration",
    [
        lambda: FProfileConfig("axis", 1.0, -1),
        lambda: FProfileConfig("axis", 0.0, 1),
        lambda: FProfileConfig("missing", 1.0, 1),
        lambda: FProfileConfig("axis", 1.0, 1, 0.0),
        lambda: PressureProfileConfig("explicit", 0.0, "error"),
        lambda: PressureProfileConfig("axis", 0.0, "clip"),
    ],
)
def test_profile_configuration_rejects_ambiguous_or_unsafe_values(configuration) -> None:
    with pytest.raises(ValueError):
        configuration()
