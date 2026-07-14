from __future__ import annotations

import numpy as np
import pytest

from solver.geqdsk.current import ampere_current_hat_from_boundary, compute_plasma_current
from solver.reference.contour_geometry import Curve, signed_area
from solver.reference.plasma_current import PlasmaSource
from solver.reference.units import PhysicalScale


def source_fixture() -> PlasmaSource:
    R = np.array([0.9, 1.0, 1.1, 1.2])
    Z = np.array([-0.02, 0.01, 0.03, -0.01])
    j = np.array([-0.4, -0.3, -0.2, -0.1])
    weights = np.array([0.01, 0.015, 0.012, 0.02])
    weighted = j * weights
    return PlasmaSource(
        method="unit_test",
        R_hat=R,
        Z_hat=Z,
        j_phi_hat=j,
        area_weights_hat2=weights,
        weighted_current_hat=weighted,
        plasma_current_hat=float(np.sum(weighted)),
        plasma_area_hat2=float(np.sum(weights)),
        nominal_shape=(2, 2),
        mask_point_count=4,
    )


def test_current_is_integrated_not_replaced_by_declared_sign() -> None:
    source = source_fixture()
    scale = PhysicalScale(1.7, 3.4)
    result = compute_plasma_current(
        source,
        scale,
        declared_plasma_current_sign=-1,
        ampere_current_hat=source.plasma_current_hat,
    )
    expected = source.plasma_current_hat * scale.current_scale_a
    assert result.current_a == pytest.approx(expected)
    assert result.current_from_si_quadrature_a == pytest.approx(expected)
    assert result.normalization_relative_error < 2e-16
    assert result.computed_plasma_current_sign == -1
    assert result.success

    mismatch = compute_plasma_current(
        source,
        scale,
        declared_plasma_current_sign=1,
        ampere_current_hat=source.plasma_current_hat,
    )
    assert mismatch.current_a == result.current_a
    assert not mismatch.success
    assert any("sign disagrees" in error for error in mismatch.errors)


def test_ampere_loop_sign_and_magnitude_for_manufactured_solovev_source() -> None:
    # psi_hat=a*R_hat**4/8 gives J_phi_hat=-a*R_hat.  For a circle centered
    # at Rc, integral J dR dZ = -a*pi*Rc*r**2 exactly.
    a_hat = 1.3
    center_R = 1.1
    radius = 0.17
    theta = np.linspace(0.0, 2.0 * np.pi, 512, endpoint=False)
    points = np.column_stack(
        (center_R + radius * np.cos(theta), radius * np.sin(theta))
    )
    curve = Curve(points, 0.0, "manufactured_circle", True, "counter_clockwise")

    def dR(R, Z):
        return 0.5 * a_hat * R**3

    def dZ(R, Z):
        return np.zeros_like(R)

    ampere = ampere_current_hat_from_boundary(curve, dR, dZ)
    expected = -a_hat * center_R * abs(signed_area(points))
    assert ampere == pytest.approx(expected, rel=2e-14)

    reversed_curve = Curve(
        points[::-1], 0.0, "manufactured_circle_cw", True, "clockwise"
    )
    assert ampere_current_hat_from_boundary(reversed_curve, dR, dZ) == pytest.approx(
        expected, rel=2e-14
    )


def test_ampere_disagreement_fails_and_missing_check_warns() -> None:
    source = source_fixture()
    scale = PhysicalScale(1.0, 1.0)
    failed = compute_plasma_current(
        source,
        scale,
        declared_plasma_current_sign=-1,
        ampere_current_hat=2.0 * source.plasma_current_hat,
        ampere_relative_failure=1e-3,
    )
    assert not failed.success
    assert any("Ampere-loop" in error for error in failed.errors)

    missing = compute_plasma_current(
        source, scale, declared_plasma_current_sign=-1
    )
    assert missing.success
    assert any("not supplied" in warning for warning in missing.warnings)


def test_current_rejects_invalid_sign_or_corrupt_source() -> None:
    source = source_fixture()
    scale = PhysicalScale(1.0, 1.0)
    with pytest.raises(ValueError, match="must be -1"):
        compute_plasma_current(source, scale, declared_plasma_current_sign=0)
    corrupt = PlasmaSource(
        method=source.method,
        R_hat=source.R_hat,
        Z_hat=source.Z_hat,
        j_phi_hat=source.j_phi_hat,
        area_weights_hat2=source.area_weights_hat2,
        weighted_current_hat=source.weighted_current_hat,
        plasma_current_hat=source.plasma_current_hat + 0.1,
        plasma_area_hat2=source.plasma_area_hat2,
        nominal_shape=source.nominal_shape,
        mask_point_count=source.mask_point_count,
    )
    with pytest.raises(ValueError, match="stored current"):
        compute_plasma_current(corrupt, scale, declared_plasma_current_sign=-1)
