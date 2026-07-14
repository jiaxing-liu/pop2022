from __future__ import annotations

import numpy as np
import pytest
from scipy.special import ellipe, ellipk

from solver.reference.green_function import ring_green_hat
from solver.reference.units import (
    MU0_SI,
    TWO_PI,
    PhysicalScale,
    psi_wb_per_rad,
    total_poloidal_flux_wb,
)


def test_nonunit_scales_and_inverse_conversions() -> None:
    scale = PhysicalScale(reference_major_radius_m=2.3, reference_magnetic_field_t=4.7)
    values = np.array([-0.25, 0.0, 1.75])
    conversions = (
        (scale.length_to_si, scale.length_to_hat),
        (scale.magnetic_field_to_si, scale.magnetic_field_to_hat),
        (scale.flux_to_si, scale.flux_to_hat),
        (scale.pressure_to_si, scale.pressure_to_hat),
        (scale.f_to_si, scale.f_to_hat),
        (scale.current_density_to_si, scale.current_density_to_hat),
        (scale.current_to_si, scale.current_to_hat),
        (scale.area_to_si, scale.area_to_hat),
        (scale.pprime_to_si, scale.pprime_to_hat),
        (scale.ffprim_to_si, scale.ffprim_to_hat),
    )
    for forward, inverse in conversions:
        np.testing.assert_allclose(inverse(forward(values)), values, rtol=2e-15, atol=0.0)

    assert scale.flux_scale_wb_per_rad == pytest.approx(2.3**2 * 4.7)
    assert scale.pressure_scale_pa == pytest.approx(4.7**2 / MU0_SI)
    assert scale.current_density_scale_a_per_m2 == pytest.approx(4.7 / (MU0_SI * 2.3))
    assert scale.current_scale_a == pytest.approx(4.7 * 2.3 / MU0_SI)


def test_current_density_area_integral_has_same_scale_as_current() -> None:
    scale = PhysicalScale(1.7, 3.2)
    j_hat = np.array([-2.0, 0.5, 1.25])
    area_hat2 = np.array([0.02, 0.03, 0.04])
    current_from_si_integral = np.sum(
        scale.current_density_to_si(j_hat) * scale.area_to_si(area_hat2)
    )
    current_from_normalized_integral = float(scale.current_to_si(np.sum(j_hat * area_hat2)))
    assert current_from_si_integral == pytest.approx(current_from_normalized_integral)


def test_flux_scaling_preserves_poloidal_field_without_extra_two_pi() -> None:
    scale = PhysicalScale(2.4, 5.1)
    R_hat = 1.17
    Z_hat = -0.13
    # Manufactured psi_hat = R_hat**2/2 + 0.3*R_hat*Z_hat.
    dpsi_dR_hat = R_hat + 0.3 * Z_hat
    dpsi_dZ_hat = 0.3 * R_hat
    B_R_hat = -dpsi_dZ_hat / R_hat
    B_Z_hat = dpsi_dR_hat / R_hat

    R_si = float(scale.length_to_si(R_hat))
    dpsi_dR_si = scale.reference_major_radius_m * scale.reference_magnetic_field_t * dpsi_dR_hat
    dpsi_dZ_si = scale.reference_major_radius_m * scale.reference_magnetic_field_t * dpsi_dZ_hat
    B_R_si = -dpsi_dZ_si / R_si
    B_Z_si = dpsi_dR_si / R_si

    assert B_R_si == pytest.approx(float(scale.magnetic_field_to_si(B_R_hat)))
    assert B_Z_si == pytest.approx(float(scale.magnetic_field_to_si(B_Z_hat)))
    assert B_R_si != pytest.approx(float(scale.magnetic_field_to_si(B_R_hat)) / TWO_PI)


def test_two_pi_conversion_is_explicit_and_exactly_once() -> None:
    psi = np.array([-0.3, 0.0, 2.5])
    total = total_poloidal_flux_wb(psi)
    np.testing.assert_allclose(total, TWO_PI * psi, rtol=0.0, atol=0.0)
    np.testing.assert_allclose(psi_wb_per_rad(total), psi, rtol=2e-16, atol=0.0)


def test_normalized_loop_flux_matches_independent_si_vector_potential() -> None:
    scale = PhysicalScale(2.2, 3.7)
    field_R_hat, field_Z_hat = 1.08, -0.04
    source_R_hat, source_Z_hat = 0.73, 0.31
    current_a = -8.4e5
    field_R_m = field_R_hat * scale.reference_major_radius_m
    source_R_m = source_R_hat * scale.reference_major_radius_m
    delta_Z_m = (field_Z_hat - source_Z_hat) * scale.reference_major_radius_m
    m = 4.0 * field_R_m * source_R_m / (
        (field_R_m + source_R_m) ** 2 + delta_Z_m**2
    )
    k = np.sqrt(m)
    # Standard SI circular-loop vector potential, independently arranged from
    # the normalized Green expression under test.
    A_phi_t_m = (
        MU0_SI
        * current_a
        / (np.pi * k)
        * np.sqrt(source_R_m / field_R_m)
        * ((1.0 - 0.5 * m) * ellipk(m) - ellipe(m))
    )
    psi_from_vector_potential = field_R_m * A_phi_t_m
    current_hat = float(scale.current_to_hat(current_a))
    psi_from_normalized_green = float(
        scale.flux_to_si(
            ring_green_hat(
                field_R_hat,
                field_Z_hat,
                source_R_hat,
                source_Z_hat,
            )
            * current_hat
        )
    )
    assert psi_from_normalized_green == pytest.approx(
        psi_from_vector_potential, rel=2e-14
    )


def test_solovev_profile_derivatives_reproduce_dimensional_current_density() -> None:
    scale = PhysicalScale(1.9, 2.6)
    a_hat, b_hat = 1.2, -1.0
    R_hat = np.array([0.93, 1.0, 1.08])
    R_si = scale.length_to_si(R_hat)
    pprime_si = scale.solovev_pprime_si(a_hat)
    ffprim_si = scale.solovev_ffprim_si(b_hat)

    j_from_profiles = R_si * pprime_si + ffprim_si / (MU0_SI * R_si)
    j_hat = -a_hat * R_hat - b_hat / R_hat
    np.testing.assert_allclose(
        j_from_profiles,
        scale.current_density_to_si(j_hat),
        rtol=1e-14,
        atol=5e-10,
    )


@pytest.mark.parametrize(
    ("R_ref", "B_ref", "message"),
    [
        (0.0, 1.0, "major_radius"),
        (-1.0, 1.0, "major_radius"),
        (1.0, 0.0, "magnetic_field"),
        (1.0, -2.0, "magnetic_field"),
        (np.nan, 1.0, "major_radius"),
    ],
)
def test_physical_scale_rejects_invalid_or_signed_magnitudes(
    R_ref: float, B_ref: float, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        PhysicalScale(R_ref, B_ref)


def test_conversions_reject_nonfinite_values() -> None:
    scale = PhysicalScale(1.0, 1.0)
    with pytest.raises(ValueError, match="finite"):
        scale.flux_to_si([0.0, np.inf])
