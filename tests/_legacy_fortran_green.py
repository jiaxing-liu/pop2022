"""Test-only translation of the original Fortran Carlson integrals.

This module intentionally preserves the loose Numerical Recipes stopping
criteria used by ``mycoil.f90``.  Production code must use SciPy's complete
elliptic integrals instead.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]


def _single(value: float) -> float:
    """Model an unsuffixed Fortran REAL literal promoted to REAL*8."""

    return float(np.float32(value))


def _single_ratio(numerator: float, denominator: float) -> float:
    return float(np.float32(numerator) / np.float32(denominator))


def _rf(x: float, y: float, z: float) -> float:
    # Constants and operations follow the original Fortran function rf.
    # The source omits the D exponent on these PARAMETER expressions, so
    # gfortran evaluates them in default REAL before assigning to REAL*8.
    errtol = _single(0.08)
    third = _single_ratio(1.0, 3.0)
    c1 = _single_ratio(1.0, 24.0)
    c2 = _single(0.1)
    c3 = _single_ratio(3.0, 44.0)
    c4 = _single_ratio(1.0, 14.0)
    xt, yt, zt = x, y, z
    while True:
        sqrtx = math.sqrt(xt)
        sqrty = math.sqrt(yt)
        sqrtz = math.sqrt(zt)
        alamb = sqrtx * (sqrty + sqrtz) + sqrty * sqrtz
        xt = 0.25 * (xt + alamb)
        yt = 0.25 * (yt + alamb)
        zt = 0.25 * (zt + alamb)
        ave = third * (xt + yt + zt)
        delx = (ave - xt) / ave
        dely = (ave - yt) / ave
        delz = (ave - zt) / ave
        if max(abs(delx), abs(dely), abs(delz)) <= errtol:
            break
    e2 = delx * dely - delz**2
    e3 = delx * dely * delz
    return (1.0 + (c1 * e2 - c2 - c3 * e3) * e2 + c4 * e3) / math.sqrt(ave)


def _rd(x: float, y: float, z: float) -> float:
    # Constants and operations follow the original Fortran function rd.
    errtol = _single(0.05)
    c1 = _single_ratio(3.0, 14.0)
    c2 = _single_ratio(1.0, 6.0)
    c3 = _single_ratio(9.0, 22.0)
    c4 = _single_ratio(3.0, 26.0)
    c5 = 0.25 * c3
    c6 = 1.5 * c4
    xt, yt, zt = x, y, z
    total = 0.0
    fac = 1.0
    while True:
        sqrtx = math.sqrt(xt)
        sqrty = math.sqrt(yt)
        sqrtz = math.sqrt(zt)
        alamb = sqrtx * (sqrty + sqrtz) + sqrty * sqrtz
        total += fac / (sqrtz * (zt + alamb))
        fac *= 0.25
        xt = 0.25 * (xt + alamb)
        yt = 0.25 * (yt + alamb)
        zt = 0.25 * (zt + alamb)
        # ``.2`` is likewise an unsuffixed default-REAL literal in mycoil.f90.
        ave = _single(0.2) * (xt + yt + 3.0 * zt)
        delx = (ave - xt) / ave
        dely = (ave - yt) / ave
        delz = (ave - zt) / ave
        if max(abs(delx), abs(dely), abs(delz)) <= errtol:
            break
    ea = delx * dely
    eb = delz * delz
    ec = ea - eb
    ed = ea - 6.0 * eb
    ee = ed + 2.0 * ec
    correction = (
        1.0
        + ed * (-c1 + c5 * ed - c6 * delz * ee)
        + delz * (c2 * ee + delz * (-c3 * ec + delz * c4 * ea))
    )
    return 3.0 * total + fac * correction / (ave * math.sqrt(ave))


def _green_scalar(field_r: float, field_z: float, source_r: float, source_z: float) -> float:
    m = 4.0 * field_r * source_r / (
        (field_r + source_r) ** 2 + (field_z - source_z) ** 2
    )
    k = math.sqrt(m)
    # At phi=pi/2: cos(phi)**2 is not forced to exact zero in Fortran.
    phi = 3.1415926535897932 / 2.0
    sine = math.sin(phi)
    cosine2 = math.cos(phi) ** 2
    q = (1.0 - sine * k) * (1.0 + sine * k)
    first = sine * _rf(cosine2, q, 1.0)
    second = sine * (_rf(cosine2, q, 1.0) - (sine * k) ** 2 * _rd(cosine2, q, 1.0) / 3.0)
    return math.sqrt(field_r * source_r) * (
        (2.0 - m) * first - 2.0 * second
    ) / (2.0 * math.pi * math.sqrt(m))


def legacy_ring_green_hat(
    field_r: ArrayLike,
    field_z: ArrayLike,
    source_r: ArrayLike,
    source_z: ArrayLike,
) -> FloatArray:
    """Evaluate the historical Fortran approximation element by element."""

    arrays = np.broadcast_arrays(
        np.asarray(field_r, dtype=np.float64),
        np.asarray(field_z, dtype=np.float64),
        np.asarray(source_r, dtype=np.float64),
        np.asarray(source_z, dtype=np.float64),
    )
    result = np.empty(arrays[0].shape, dtype=np.float64)
    for index in np.ndindex(result.shape):
        result[index] = _green_scalar(*(float(array[index]) for array in arrays))
    return result
