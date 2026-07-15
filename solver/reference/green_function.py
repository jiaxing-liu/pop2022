"""Axisymmetric circular-filament Green function in normalized units."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.special import ellipe, ellipk


FloatArray = NDArray[np.float64]


def _broadcast_coordinates(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
) -> tuple[FloatArray, FloatArray, FloatArray, FloatArray]:
    arrays = tuple(
        np.asarray(value, dtype=np.float64)
        for value in (field_R_hat, field_Z_hat, source_R_hat, source_Z_hat)
    )
    field_R, field_Z, source_R, source_Z = np.broadcast_arrays(*arrays)
    if not all(np.all(np.isfinite(array)) for array in (field_R, field_Z, source_R, source_Z)):
        raise ValueError("Green-function coordinates must be finite")
    if np.any(field_R <= 0.0) or np.any(source_R <= 0.0):
        raise ValueError("Green-function field and source radii must be positive")
    return field_R, field_Z, source_R, source_Z


def elliptic_parameter_m(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
    *,
    epsilon_hat2: float = 0.0,
) -> FloatArray:
    if not np.isfinite(epsilon_hat2) or epsilon_hat2 < 0.0:
        raise ValueError("green epsilon_hat2 must be finite and nonnegative")
    field_R, field_Z, source_R, source_Z = _broadcast_coordinates(
        field_R_hat, field_Z_hat, source_R_hat, source_Z_hat
    )
    separation_hat2 = (
        (field_R - source_R) ** 2
        + (field_Z - source_Z) ** 2
        + float(epsilon_hat2)
    )
    if np.any(separation_hat2 == 0.0):
        raise ValueError("unregularized field point lies on a filament source")
    denominator = (field_R + source_R) ** 2 + (field_Z - source_Z) ** 2 + float(
        epsilon_hat2
    )
    m = 4.0 * field_R * source_R / denominator
    if np.any(m < 0.0) or np.any(m > 1.0 + 64.0 * np.finfo(float).eps):
        raise ValueError("computed elliptic parameter m lies outside [0,1]")
    # A positive separation mathematically implies m<1; correct only roundoff at
    # the endpoint, never a true coincident filament (already rejected above).
    return np.minimum(m, np.nextafter(1.0, 0.0))


def ring_green_hat(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
    *,
    epsilon_hat2: float = 0.0,
    small_m_threshold: float = 1.0e-5,
) -> FloatArray:
    """Return normalized poloidal flux per normalized filament current.

    SciPy's complete elliptic integrals take the parameter ``m=k**2``. A series
    is used for small m because the direct combination subtracts nearly equal
    values.
    """

    if not 0.0 < small_m_threshold < 0.1:
        raise ValueError("small_m_threshold must lie between zero and 0.1")
    field_R, field_Z, source_R, source_Z = _broadcast_coordinates(
        field_R_hat, field_Z_hat, source_R_hat, source_Z_hat
    )
    m = elliptic_parameter_m(
        field_R,
        field_Z,
        source_R,
        source_Z,
        epsilon_hat2=epsilon_hat2,
    )
    sqrt_radius = np.sqrt(field_R * source_R)
    result = np.empty_like(m)
    small = m < small_m_threshold
    if np.any(small):
        ms = m[small]
        # [(2-m)K(m)-2E(m)] = pi*m^2/16 *
        # (1 + 3m/4 + 75m^2/128 + O(m^3)).
        result[small] = (
            sqrt_radius[small]
            * ms ** 1.5
            / 32.0
            * (1.0 + 0.75 * ms + 75.0 * ms**2 / 128.0)
        )
    if np.any(~small):
        ml = m[~small]
        combination = (2.0 - ml) * ellipk(ml) - 2.0 * ellipe(ml)
        result[~small] = (
            sqrt_radius[~small] * combination / (2.0 * np.pi * np.sqrt(ml))
        )
    if not np.all(np.isfinite(result)):
        raise FloatingPointError("Green-function evaluation produced NaN or Inf")
    return result


def ring_flux_hat(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
    current_hat: ArrayLike,
    *,
    epsilon_hat2: float = 0.0,
) -> FloatArray:
    current = np.asarray(current_hat, dtype=np.float64)
    if not np.all(np.isfinite(current)):
        raise ValueError("filament current must be finite")
    return ring_green_hat(
        field_R_hat,
        field_Z_hat,
        source_R_hat,
        source_Z_hat,
        epsilon_hat2=epsilon_hat2,
    ) * current


def ring_field_hat(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
    *,
    epsilon_hat2: float = 0.0,
) -> tuple[FloatArray, FloatArray]:
    """Return normalized ``(B_R,B_Z)`` per normalized circular-loop current.

    This direct loop-field expression is independently arranged from the
    vector-potential formula in :func:`ring_green_hat`; SciPy receives the
    elliptic parameter ``m=k**2``.
    """

    field_R, field_Z, source_R, source_Z = _broadcast_coordinates(
        field_R_hat, field_Z_hat, source_R_hat, source_Z_hat
    )
    if not np.isfinite(epsilon_hat2) or epsilon_hat2 < 0.0:
        raise ValueError("ring-field epsilon_hat2 must be finite and nonnegative")
    delta_Z = field_Z - source_Z
    near_denominator = (
        (field_R - source_R) ** 2 + delta_Z**2 + float(epsilon_hat2)
    )
    if np.any(near_denominator == 0.0):
        raise ValueError("unregularized field point lies on a filament source")
    far_denominator = (
        (field_R + source_R) ** 2 + delta_Z**2 + float(epsilon_hat2)
    )
    m = 4.0 * field_R * source_R / far_denominator
    if np.any(m < 0.0) or np.any(m > 1.0 + 64.0 * np.finfo(float).eps):
        raise ValueError("ring-field elliptic parameter lies outside [0,1]")
    m = np.minimum(m, np.nextafter(1.0, 0.0))
    K = ellipk(m)
    E = ellipe(m)
    scale = 1.0 / (2.0 * np.pi * np.sqrt(far_denominator))
    B_R = (
        scale
        * delta_Z
        / field_R
        * (
            -K
            + (source_R**2 + field_R**2 + delta_Z**2)
            / near_denominator
            * E
        )
    )
    B_Z = scale * (
        K
        + (source_R**2 - field_R**2 - delta_Z**2)
        / near_denominator
        * E
    )
    if not np.all(np.isfinite(B_R)) or not np.all(np.isfinite(B_Z)):
        raise FloatingPointError("ring-field evaluation produced NaN or Inf")
    return np.asarray(B_R, dtype=np.float64), np.asarray(B_Z, dtype=np.float64)
