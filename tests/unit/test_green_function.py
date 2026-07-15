from __future__ import annotations

import numpy as np
import pytest
from scipy.special import ellipe, ellipk

from solver.reference.green_function import (
    elliptic_parameter_m,
    ring_field_hat,
    ring_flux_hat,
    ring_green_hat,
)


def test_elliptic_parameter_is_k_squared_and_direct_formula_matches() -> None:
    field_R, field_Z = 1.03, -0.04
    source_R, source_Z = 0.72, 0.35
    m = float(elliptic_parameter_m(field_R, field_Z, source_R, source_Z))
    expected_m = 4 * field_R * source_R / (
        (field_R + source_R) ** 2 + (field_Z - source_Z) ** 2
    )
    assert m == pytest.approx(expected_m, rel=0.0, abs=2e-16)
    expected = np.sqrt(field_R * source_R) * (
        (2 - m) * ellipk(m) - 2 * ellipe(m)
    ) / (2 * np.pi * np.sqrt(m))
    assert float(ring_green_hat(field_R, field_Z, source_R, source_Z)) == pytest.approx(expected, rel=3e-15)


def test_green_reciprocity_and_vertical_evenness() -> None:
    field_R = np.array([0.8, 0.95, 1.2])
    field_Z = np.array([-0.2, 0.0, 0.13])
    source_R = np.array([1.3, 0.72, 0.9])
    source_Z = np.array([0.4, -0.1, 0.03])
    forward = ring_green_hat(field_R, field_Z, source_R, source_Z)
    reverse = ring_green_hat(source_R, source_Z, field_R, field_Z)
    reflected = ring_green_hat(field_R, -field_Z, source_R, -source_Z)
    np.testing.assert_allclose(forward, reverse, rtol=3e-15, atol=2e-16)
    np.testing.assert_allclose(forward, reflected, rtol=3e-15, atol=2e-16)


def test_small_m_series_is_finite_and_has_far_field_decay() -> None:
    source_R = 1.0
    source_Z = 0.0
    near = float(ring_green_hat(1.0, 10.0, source_R, source_Z))
    far = float(ring_green_hat(1.0, 1000.0, source_R, source_Z))
    assert np.isfinite(near) and np.isfinite(far)
    assert 0.0 < far < near


def test_current_linearity_and_superposition() -> None:
    unit = ring_green_hat(1.0, 0.0, 1.4, 0.3)
    assert ring_flux_hat(1.0, 0.0, 1.4, 0.3, -2.5) == pytest.approx(-2.5 * unit)
    total = ring_flux_hat(1.0, 0.0, 1.4, 0.3, 2.0) + ring_flux_hat(
        1.0, 0.0, 0.7, -0.4, -1.0
    )
    explicit = 2.0 * ring_green_hat(1.0, 0.0, 1.4, 0.3) - ring_green_hat(
        1.0, 0.0, 0.7, -0.4
    )
    assert total == pytest.approx(explicit)


def test_direct_ring_field_matches_independent_flux_derivatives() -> None:
    field_R = np.array([0.83, 1.02, 1.19])
    field_Z = np.array([-0.17, 0.03, 0.22])
    source_R = np.array([1.21, 0.76, 0.91])
    source_Z = np.array([0.31, -0.19, 0.04])
    B_R, B_Z = ring_field_hat(field_R, field_Z, source_R, source_Z)
    step = 2.0e-6
    dpsi_dR = (
        ring_green_hat(field_R + step, field_Z, source_R, source_Z)
        - ring_green_hat(field_R - step, field_Z, source_R, source_Z)
    ) / (2.0 * step)
    dpsi_dZ = (
        ring_green_hat(field_R, field_Z + step, source_R, source_Z)
        - ring_green_hat(field_R, field_Z - step, source_R, source_Z)
    ) / (2.0 * step)
    np.testing.assert_allclose(B_R, -dpsi_dZ / field_R, rtol=2.0e-9, atol=2.0e-11)
    np.testing.assert_allclose(B_Z, dpsi_dR / field_R, rtol=2.0e-9, atol=2.0e-11)


def test_coincident_filament_requires_regularization() -> None:
    with pytest.raises(ValueError, match="filament"):
        ring_green_hat(1.0, 0.0, 1.0, 0.0)
    regularized = ring_green_hat(1.0, 0.0, 1.0, 0.0, epsilon_hat2=1e-12)
    assert np.isfinite(regularized) and regularized > 0.0


@pytest.mark.parametrize("epsilon", [-1.0, np.nan, np.inf])
def test_bad_epsilon_is_rejected(epsilon: float) -> None:
    with pytest.raises(ValueError):
        ring_green_hat(1.0, 0.0, 1.2, 0.1, epsilon_hat2=epsilon)
